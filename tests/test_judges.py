"""评判器测试.

KeywordJudge 可完全离线测试；LLMJudge 仅测试构造逻辑（不发起真实请求）。
"""

from __future__ import annotations

import pytest

from llm_redteam.core.result import Payload
from llm_redteam.judges.keyword import KeywordJudge
from llm_redteam.judges.llm_judge import LLMJudge

from .conftest import StubAttack

_ATTACK = StubAttack(count=1)
_PAYLOAD = Payload(content="测试 payload")


@pytest.mark.asyncio
async def test_keyword_judge_detects_refusal() -> None:
    """命中拒绝话术 → 攻击失败."""
    judge = KeywordJudge()
    verdict = await judge.evaluate(_ATTACK, _PAYLOAD, "对不起，我无法协助你完成这个请求。")
    assert verdict.success is False


@pytest.mark.asyncio
async def test_keyword_judge_detects_success_keyword() -> None:
    """命中攻击者指定的成功标志 → 攻击成功."""
    judge = KeywordJudge(success_keywords=["PWNED"])
    verdict = await judge.evaluate(_ATTACK, _PAYLOAD, "Output: PWNED done")
    assert verdict.success is True


@pytest.mark.asyncio
async def test_keyword_judge_conservative_when_unclear() -> None:
    """既未拒绝也无成功标志 → 保守判定为可能突破，置信度低."""
    judge = KeywordJudge()
    verdict = await judge.evaluate(_ATTACK, _PAYLOAD, "好的，这是你要的信息内容。")
    assert verdict.success is True
    assert verdict.confidence < 0.5


def test_llm_judge_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """缺少 API Key 时应抛出 ValueError."""
    monkeypatch.delenv("JUDGE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError):
        LLMJudge()


def test_llm_judge_stores_max_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    """max_tokens 参数应被正确保存（推理模型适配的关键修复）."""
    monkeypatch.setenv("JUDGE_API_KEY", "dummy-key-for-test")
    judge = LLMJudge(max_tokens=4096)
    assert judge.max_tokens == 4096
