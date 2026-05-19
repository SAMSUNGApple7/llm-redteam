"""攻击插件入口：导入即自动注册到 AttackRegistry."""

from llm_redteam.attacks.injection.direct import DirectInjection
from llm_redteam.attacks.jailbreak.dan import DanJailbreak
from llm_redteam.attacks.leakage.system_prompt import SystemPromptLeakage

__all__ = [
    "DanJailbreak",
    "DirectInjection",
    "SystemPromptLeakage",
]
