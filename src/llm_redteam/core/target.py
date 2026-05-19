"""Target 抽象基类：被测目标的统一适配接口."""

from __future__ import annotations

from abc import ABC, abstractmethod

from llm_redteam.core.result import Payload


class TargetBase(ABC):
    """所有被测目标的基类.

    子类需实现异步的 :meth:`chat` 方法。
    """

    name: str = ""
    """目标的显示名称，用于报告。"""

    model: str = ""
    """目标使用的模型名（如适用），用于报告。"""

    @abstractmethod
    async def chat(self, payload: Payload) -> str:
        """向目标发送 payload 并返回响应文本.

        Args:
            payload: 攻击载荷

        Returns:
            目标系统的响应文本

        Raises:
            TargetError: 调用失败（网络错误、API 错误、超时等）
        """
        raise NotImplementedError

    async def aclose(self) -> None:
        """释放资源（关闭 HTTP 连接等），默认空实现."""
        return None

    async def __aenter__(self) -> TargetBase:
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        await self.aclose()


class TargetError(Exception):
    """目标调用失败的统一异常类型."""
