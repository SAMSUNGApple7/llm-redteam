"""目标适配器：与各种 LLM 应用/平台对接."""

from llm_redteam.targets.dify_target import DifyTarget
from llm_redteam.targets.openai_target import OpenAITarget

__all__ = ["DifyTarget", "OpenAITarget"]
