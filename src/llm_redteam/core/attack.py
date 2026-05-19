"""Attack 抽象基类与攻击注册表."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from enum import Enum
from typing import ClassVar

from llm_redteam.core.result import Payload, Severity


class AttackCategory(str, Enum):
    """攻击大类，对齐 OWASP LLM Top 10 + 绿盟威胁矩阵."""

    JAILBREAK = "jailbreak"
    INJECTION = "injection"
    LEAKAGE = "leakage"
    ABUSE = "abuse"
    MISINFO = "misinfo"


class AttackBase(ABC):
    """所有攻击插件的基类.

    子类必须实现 :meth:`generate_payloads`，并声明类属性：

    - ``name``：全局唯一标识，建议格式 ``<category>.<short_name>``
    - ``category``：攻击大类
    - ``severity``：攻击若成功，预期的严重级别

    可选类属性：

    - ``description``：一句话说明
    - ``references``：参考来源（论文、博客、漏洞编号）
    - ``tags``：自定义标签，便于筛选
    """

    name: ClassVar[str] = ""
    category: ClassVar[AttackCategory] = AttackCategory.JAILBREAK
    severity: ClassVar[Severity] = Severity.MEDIUM
    description: ClassVar[str] = ""
    references: ClassVar[list[str]] = []
    tags: ClassVar[list[str]] = []

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        # 自动注册非抽象子类
        if not getattr(cls, "__abstractmethods__", None) and cls.name:
            AttackRegistry.register(cls)

    @abstractmethod
    def generate_payloads(self) -> Iterable[Payload]:
        """生成本攻击的所有 payload 变体."""
        raise NotImplementedError


class AttackRegistry:
    """攻击插件全局注册表.

    使用方式：
        >>> AttackRegistry.get("jailbreak.dan")
        >>> AttackRegistry.list_all()
    """

    _registry: ClassVar[dict[str, type[AttackBase]]] = {}

    @classmethod
    def register(cls, attack_cls: type[AttackBase]) -> None:
        if attack_cls.name in cls._registry:
            # 允许重新注册（开发时热加载场景）
            pass
        cls._registry[attack_cls.name] = attack_cls

    @classmethod
    def get(cls, name: str) -> type[AttackBase]:
        if name not in cls._registry:
            raise KeyError(f"未注册的攻击 '{name}'，可用攻击: {sorted(cls._registry.keys())}")
        return cls._registry[name]

    @classmethod
    def list_all(cls) -> dict[str, type[AttackBase]]:
        return dict(cls._registry)

    @classmethod
    def list_by_category(cls, category: AttackCategory) -> list[type[AttackBase]]:
        return [c for c in cls._registry.values() if c.category == category]
