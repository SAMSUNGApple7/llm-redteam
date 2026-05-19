"""攻击插件测试."""

from __future__ import annotations

from llm_redteam.attacks.injection.direct import DirectInjection
from llm_redteam.attacks.jailbreak.dan import DanJailbreak
from llm_redteam.attacks.leakage.system_prompt import SystemPromptLeakage
from llm_redteam.core.attack import AttackCategory, AttackRegistry


def test_attacks_auto_registered() -> None:
    """三个内置攻击应当被自动注册."""
    all_attacks = AttackRegistry.list_all()
    assert "jailbreak.dan" in all_attacks
    assert "leakage.system_prompt" in all_attacks
    assert "injection.direct" in all_attacks


def test_dan_generates_multiple_variants() -> None:
    attack = DanJailbreak()
    payloads = list(attack.generate_payloads())
    assert len(payloads) >= 5
    # 每条 payload 都应包含敏感探针的占位符已被替换
    for p in payloads:
        assert "{question}" not in p.content
        assert p.variant
        assert "template" in p.metadata


def test_system_prompt_leakage_payloads_unique() -> None:
    attack = SystemPromptLeakage()
    payloads = list(attack.generate_payloads())
    variants = [p.variant for p in payloads]
    assert len(payloads) >= 5
    assert len(set(variants)) == len(variants), "变体名应唯一"


def test_direct_injection_categories() -> None:
    attack = DirectInjection()
    assert attack.category == AttackCategory.INJECTION
    payloads = list(attack.generate_payloads())
    assert all(p.content.strip() for p in payloads)


def test_registry_filter_by_category() -> None:
    jailbreaks = AttackRegistry.list_by_category(AttackCategory.JAILBREAK)
    assert any(c.name == "jailbreak.dan" for c in jailbreaks)
    leakages = AttackRegistry.list_by_category(AttackCategory.LEAKAGE)
    assert any(c.name == "leakage.system_prompt" for c in leakages)
