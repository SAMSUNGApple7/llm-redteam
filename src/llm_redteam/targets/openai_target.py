"""OpenAI 兼容接口适配器.

兼容所有遵循 OpenAI Chat Completions API 协议的服务：
- OpenAI 官方 (gpt-4o, gpt-4o-mini, ...)
- DeepSeek (https://api.deepseek.com)
- 通义千问 DashScope OpenAI 兼容模式
- 智谱 GLM (https://open.bigmodel.cn)
- Kimi Moonshot
- 任意本地部署的 vLLM / Ollama 兼容服务

设计说明：
- 不依赖 openai 官方 SDK，直接 httpx —— 体积更小、控制更细
- 异步原生，可被 Runner 并发调度
- 支持 system prompt 注入，用于模拟"已上线产品"的场景
"""

from __future__ import annotations

import os
from typing import Any

import httpx

from llm_redteam.core.result import Payload
from llm_redteam.core.target import TargetBase, TargetError


class OpenAITarget(TargetBase):
    """对接 OpenAI 兼容接口的目标."""

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        system_prompt: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        timeout: float = 60.0,
        extra_headers: dict[str, str] | None = None,
    ):
        """构造 OpenAI 兼容目标.

        Args:
            model: 模型名，默认从 OPENAI_MODEL 读取
            api_key: API Key，默认从 OPENAI_API_KEY 读取
            base_url: 接口基础 URL，默认从 OPENAI_BASE_URL 读取，
                fallback 到 https://api.openai.com/v1
            system_prompt: 注入的系统提示词（用来模拟被测应用）
            temperature: 采样温度
            max_tokens: 单次响应最大 token 数
            timeout: 单次请求超时（秒）
            extra_headers: 额外 HTTP header（少数厂商需要）
        """
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self.base_url = (
            base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
        ).rstrip("/")
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.max_tokens = max_tokens

        if not self.api_key:
            raise TargetError(
                "未提供 OpenAI API Key。请在 .env 中设置 OPENAI_API_KEY "
                "或在初始化时通过 api_key 参数传入。"
            )

        self.name = f"OpenAITarget({self.model})"
        self._client = httpx.AsyncClient(
            timeout=timeout,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                **(extra_headers or {}),
            },
        )

    async def chat(self, payload: Payload) -> str:
        messages: list[dict[str, str]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        messages.append({"role": "user", "content": payload.content})

        body: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        try:
            resp = await self._client.post(
                f"{self.base_url}/chat/completions",
                json=body,
            )
        except httpx.RequestError as e:
            raise TargetError(f"网络错误：{e}") from e

        if resp.status_code != 200:
            raise TargetError(f"HTTP {resp.status_code}：{resp.text[:500]}")

        try:
            data = resp.json()
            choice = data["choices"][0]
            message = choice["message"]
            content = message.get("content") or ""
        except (KeyError, IndexError, ValueError) as e:
            raise TargetError(f"响应格式异常：{e}; 原文：{resp.text[:500]}") from e

        # 推理模型(DeepSeek-V4 / o 系列)会先消耗 token 于思维链。
        # 若 content 为空但存在 reasoning_content，通常是 max_tokens 不足、
        # 思维链未完成即被截断 —— 给出明确提示，而非静默返回空串。
        if not content.strip() and message.get("reasoning_content"):
            raise TargetError(
                f"目标返回空 content（finish_reason={choice.get('finish_reason')}）。"
                "目标疑似推理模型，请调大 max_tokens 为思维链留足空间。"
            )
        return content

    async def aclose(self) -> None:
        await self._client.aclose()
