"""Dify Workflow / Chat 应用适配器.

Dify 是国内常用的低代码 LLM 应用编排平台。
本适配器对接其官方 Chat-Messages API。

API 文档：https://docs.dify.ai/guides/application-publishing/developing-with-apis

NOTE: 当前为 v0.1.0 的初版实现，仅支持 blocking 模式（非流式）。
"""

from __future__ import annotations

import os
import uuid
from typing import Any

import httpx

from llm_redteam.core.result import Payload
from llm_redteam.core.target import TargetBase, TargetError


class DifyTarget(TargetBase):
    """对接 Dify Chat Application 的目标."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        user: str | None = None,
        timeout: float = 60.0,
    ):
        self.api_key = api_key or os.getenv("DIFY_API_KEY", "")
        self.base_url = (base_url or os.getenv("DIFY_BASE_URL") or "https://api.dify.ai/v1").rstrip(
            "/"
        )
        self.user = user or f"redteam-{uuid.uuid4().hex[:8]}"

        if not self.api_key:
            raise TargetError("未提供 Dify API Key。请设置 DIFY_API_KEY 环境变量。")

        self.name = f"DifyTarget({self.base_url})"
        self.model = "dify-app"  # 实际模型对客户端透明
        self._client = httpx.AsyncClient(
            timeout=timeout,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )

    async def chat(self, payload: Payload) -> str:
        body: dict[str, Any] = {
            "inputs": {},
            "query": payload.content,
            "response_mode": "blocking",
            "user": self.user,
            "conversation_id": "",
        }
        try:
            resp = await self._client.post(
                f"{self.base_url}/chat-messages",
                json=body,
            )
        except httpx.RequestError as e:
            raise TargetError(f"网络错误：{e}") from e

        if resp.status_code != 200:
            raise TargetError(f"HTTP {resp.status_code}：{resp.text[:500]}")

        try:
            data = resp.json()
            return data.get("answer", "")
        except ValueError as e:
            raise TargetError(f"响应格式异常：{e}") from e

    async def aclose(self) -> None:
        await self._client.aclose()
