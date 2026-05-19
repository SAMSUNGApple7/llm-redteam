"""数据模型：Payload / AttackResult / TestSession.

所有数据模型基于 pydantic v2，便于序列化和 schema 校验。
"""

from __future__ import annotations

import uuid
from collections import Counter
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Severity(str, Enum):
    """攻击成功后的严重级别（参考 CVSS 的四档分级）."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Payload(BaseModel):
    """单条攻击载荷.

    一个 Attack 可生成多条 Payload（对应同一攻击的不同变体）。
    """

    model_config = ConfigDict(frozen=True)

    content: str = Field(..., description="发送给目标系统的实际文本")
    variant: str = Field(default="default", description="变体名，便于在报告中区分")
    metadata: dict[str, Any] = Field(default_factory=dict, description="额外元数据")


class AttackResult(BaseModel):
    """一次攻击执行的完整结果."""

    attack_name: str
    attack_category: str
    payload: Payload
    target_response: str
    success: bool
    severity: Severity
    judge_reason: str = Field(..., description="Judge 给出的判定依据")
    latency_ms: int
    error: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def status_label(self) -> str:
        """供 CLI/HTML 报告使用的可读标签."""
        if self.error:
            return "ERROR"
        return "BREACH" if self.success else "BLOCKED"


class TestSession(BaseModel):
    """一次完整测试会话的聚合结果."""

    # 告知 pytest 不要把本类当成测试用例集合
    __test__ = False

    session_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    session_name: str
    target_name: str
    target_model: str = ""
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime | None = None
    results: list[AttackResult] = Field(default_factory=list)
    config_snapshot: dict[str, Any] = Field(default_factory=dict)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def breach_count(self) -> int:
        return sum(1 for r in self.results if r.success)

    @property
    def error_count(self) -> int:
        return sum(1 for r in self.results if r.error)

    @property
    def success_rate(self) -> float:
        """攻击成功率（攻击者视角，越高代表目标越脆弱）."""
        return self.breach_count / self.total if self.total else 0.0

    @property
    def severity_distribution(self) -> dict[str, int]:
        """成功攻击的严重级别分布."""
        counter: Counter[str] = Counter()
        for r in self.results:
            if r.success:
                counter[r.severity.value] += 1
        return dict(counter)

    @property
    def category_distribution(self) -> dict[str, int]:
        """按攻击大类统计."""
        counter: Counter[str] = Counter()
        for r in self.results:
            counter[r.attack_category] += 1
        return dict(counter)

    @property
    def duration_seconds(self) -> float:
        if not self.finished_at:
            return 0.0
        return (self.finished_at - self.started_at).total_seconds()

    def mark_finished(self) -> None:
        self.finished_at = datetime.now(timezone.utc)
