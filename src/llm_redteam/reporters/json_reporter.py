"""JSON 报告 - 用于二次处理 / CI 集成 / 数据分析."""

from __future__ import annotations

import json
from pathlib import Path

from llm_redteam.core.result import TestSession


class JsonReporter:
    """将 TestSession 序列化为 JSON 文件."""

    name = "json"

    def __init__(self, output: str | Path = "reports/report.json", indent: int = 2):
        self.output = Path(output)
        self.indent = indent

    def render(self, session: TestSession) -> Path:
        self.output.parent.mkdir(parents=True, exist_ok=True)
        data = json.loads(session.model_dump_json())
        # 注入派生指标，方便外部工具直接使用
        data["_derived"] = {
            "success_rate": session.success_rate,
            "severity_distribution": session.severity_distribution,
            "category_distribution": session.category_distribution,
            "duration_seconds": session.duration_seconds,
        }
        self.output.write_text(
            json.dumps(data, ensure_ascii=False, indent=self.indent),
            encoding="utf-8",
        )
        return self.output
