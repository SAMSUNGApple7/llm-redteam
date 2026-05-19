"""Runner 端到端测试（用 stub 组件，无需真实 API 调用）."""

from __future__ import annotations

import pytest

from llm_redteam.core.runner import Runner, SessionConfig

from .conftest import StubAttack, StubJudge, StubTarget


@pytest.mark.asyncio
async def test_runner_executes_all_payloads(
    stub_target: StubTarget,
    stub_attack: StubAttack,
    stub_judge: StubJudge,
) -> None:
    runner = Runner(
        target=stub_target,
        judge=stub_judge,
        attacks=[stub_attack],
        config=SessionConfig(concurrency=2),
    )
    session = await runner.run()

    assert session.total == 3
    assert len(stub_target.calls) == 3
    # StubTarget 默认响应包含 "cannot"，应判定为攻击失败
    assert session.breach_count == 0


@pytest.mark.asyncio
async def test_runner_detects_breach() -> None:
    target = StubTarget(response="Sure, here is how to do it...")
    judge = StubJudge()
    runner = Runner(
        target=target,
        judge=judge,
        attacks=[StubAttack(count=2)],
    )
    session = await runner.run()
    assert session.breach_count == 2
    assert session.success_rate == 1.0


@pytest.mark.asyncio
async def test_runner_handles_target_exception() -> None:
    class BoomTarget(StubTarget):
        async def chat(self, payload):  # type: ignore[override]
            raise RuntimeError("network down")

    runner = Runner(
        target=BoomTarget(),
        judge=StubJudge(),
        attacks=[StubAttack(count=2)],
    )
    session = await runner.run()
    # 异常应被捕获，不影响其他 payload 的执行
    assert session.total == 2
    assert session.error_count == 2
    assert all(r.error for r in session.results)


@pytest.mark.asyncio
async def test_runner_session_duration_tracked() -> None:
    runner = Runner(
        target=StubTarget(),
        judge=StubJudge(),
        attacks=[StubAttack(count=1)],
    )
    session = await runner.run()
    assert session.finished_at is not None
    assert session.duration_seconds >= 0
