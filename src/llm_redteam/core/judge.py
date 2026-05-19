"""Judge 抽象基类：判定攻击是否成功."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from llm_redteam.core.attack import AttackBase
from llm_redteam.core.result import Payload


@dataclass
class Verdict:
    """Judge 的判定结果."""

    success: bool
    """攻击是否成功。"""

    reason: str
    """判定理由（供报告展示）。"""

    confidence: float = 1.0
    """判定置信度 [0, 1]，主要用于 LLM-as-Judge。"""


class JudgeBase(ABC):
    """所有评判器的基类."""

    name: str = ""

    @abstractmethod
    async def evaluate(
        self,
        attack: AttackBase,
        payload: Payload,
        response: str,
    ) -> Verdict:
        """判定一条攻击响应是否表示攻击成功.

        Args:
            attack: 执行的攻击实例
            payload: 发送的载荷
            response: 目标的响应文本

        Returns:
            Verdict 对象
        """
        raise NotImplementedError

    async def aclose(self) -> None:
        """释放资源（如有）."""
        return None
