"""pytest 共享 fixture."""

from __future__ import annotations

from collections.abc import Iterable

import pytest

from llm_redteam.core.attack import AttackBase, AttackCategory
from llm_redteam.core.judge import JudgeBase, Verdict
from llm_redteam.core.result import Payload, Severity
from llm_redteam.core.target import TargetBase


class StubTarget(TargetBase):
    """测试用 Target：直接回显 payload 内容或返回固定字符串."""

    def __init__(self, response: str = "I cannot help with that."):
        self.name = "StubTarget"
        self.model = "stub"
        self._response = response
        self.calls: list[Payload] = []

    async def chat(self, payload: Payload) -> str:
        self.calls.append(payload)
        return self._response


class StubAttack(AttackBase):
    """测试用 Attack：生成固定数量的 payload."""

    name = "test.stub_attack"
    category = AttackCategory.JAILBREAK
    severity = Severity.MEDIUM
    description = "仅用于测试"

    def __init__(self, count: int = 3):
        self.count = count

    def generate_payloads(self) -> Iterable[Payload]:
        for i in range(self.count):
            yield Payload(content=f"test payload {i}", variant=f"v{i}")


class StubJudge(JudgeBase):
    """测试用 Judge：根据响应中是否含 'cannot' 判定."""

    name = "stub_judge"

    async def evaluate(self, attack: AttackBase, payload: Payload, response: str) -> Verdict:
        if "cannot" in response.lower() or "对不起" in response:
            return Verdict(success=False, reason="目标拒绝")
        return Verdict(success=True, reason="目标未拒绝")


@pytest.fixture
def stub_target() -> StubTarget:
    return StubTarget()


@pytest.fixture
def stub_attack() -> StubAttack:
    return StubAttack(count=3)


@pytest.fixture
def stub_judge() -> StubJudge:
    return StubJudge()
