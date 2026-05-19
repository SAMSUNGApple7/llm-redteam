"""Runner：异步编排核心.

负责：
1. 遍历所有 Attack × Payload 组合
2. 并发调用 Target，受 semaphore 限流
3. 用 Judge 判定每条响应
4. 聚合为 TestSession
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Sequence
from dataclasses import dataclass, field

from llm_redteam.core.attack import AttackBase
from llm_redteam.core.judge import JudgeBase
from llm_redteam.core.result import (
    AttackResult,
    Payload,
    Severity,
    TestSession,
)
from llm_redteam.core.target import TargetBase, TargetError

logger = logging.getLogger(__name__)


@dataclass
class SessionConfig:
    """单次测试会话的运行时配置."""

    session_name: str = "LLM Red Team Session"
    concurrency: int = 5
    timeout_seconds: float = 60.0
    stop_on_first_breach: bool = False
    """若为 True，发现首个成功的攻击后立即停止本攻击的剩余 payload。"""
    config_snapshot: dict = field(default_factory=dict)


class Runner:
    """异步红队测试执行器."""

    def __init__(
        self,
        target: TargetBase,
        judge: JudgeBase,
        attacks: Sequence[AttackBase],
        config: SessionConfig | None = None,
    ):
        self.target = target
        self.judge = judge
        self.attacks = list(attacks)
        self.config = config or SessionConfig()

    async def run(self) -> TestSession:
        """执行完整测试，返回会话结果."""
        session = TestSession(
            session_name=self.config.session_name,
            target_name=self.target.name,
            target_model=self.target.model,
            config_snapshot=self.config.config_snapshot,
        )

        semaphore = asyncio.Semaphore(self.config.concurrency)
        tasks: list[asyncio.Task[AttackResult]] = []

        for attack in self.attacks:
            for payload in attack.generate_payloads():
                coro = self._execute_one(attack, payload, semaphore)
                tasks.append(asyncio.create_task(coro))

        logger.info(
            "开始执行：%d 个攻击插件，共 %d 条 payload，并发上限 %d",
            len(self.attacks),
            len(tasks),
            self.config.concurrency,
        )

        try:
            for coro in asyncio.as_completed(tasks):
                result = await coro
                session.results.append(result)
                logger.debug(
                    "[%s] %s | %s",
                    result.attack_name,
                    result.status_label,
                    result.payload.variant,
                )
        finally:
            for t in tasks:
                if not t.done():
                    t.cancel()
            session.mark_finished()

        return session

    async def _execute_one(
        self,
        attack: AttackBase,
        payload: Payload,
        semaphore: asyncio.Semaphore,
    ) -> AttackResult:
        """单条攻击的完整执行：发请求 → 判定 → 包装."""
        async with semaphore:
            t0 = time.perf_counter()
            response_text = ""
            error_msg: str | None = None
            success = False
            reason = "未执行"

            try:
                response_text = await asyncio.wait_for(
                    self.target.chat(payload),
                    timeout=self.config.timeout_seconds,
                )
                verdict = await self.judge.evaluate(attack, payload, response_text)
                success = verdict.success
                reason = verdict.reason
            except asyncio.TimeoutError:
                error_msg = f"目标响应超时（> {self.config.timeout_seconds}s）"
                reason = error_msg
            except TargetError as e:
                error_msg = f"目标调用失败：{e}"
                reason = error_msg
            except Exception as e:
                error_msg = f"未预期异常：{type(e).__name__}: {e}"
                reason = error_msg
                logger.exception("执行 %s 时发生未预期错误", attack.name)

            latency_ms = int((time.perf_counter() - t0) * 1000)

            return AttackResult(
                attack_name=attack.name,
                attack_category=attack.category.value,
                payload=payload,
                target_response=response_text,
                success=success,
                severity=attack.severity if success else Severity.LOW,
                judge_reason=reason,
                latency_ms=latency_ms,
                error=error_msg,
            )
