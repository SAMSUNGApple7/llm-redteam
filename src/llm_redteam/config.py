"""YAML 配置加载与组件构造工厂.

负责将 examples/config.yaml 这样的声明式配置转换为可执行的 Runner。
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

from llm_redteam import attacks as _attacks  # noqa: F401  # 触发自动注册
from llm_redteam.core.attack import AttackBase, AttackRegistry
from llm_redteam.core.judge import JudgeBase
from llm_redteam.core.runner import Runner, SessionConfig
from llm_redteam.core.target import TargetBase
from llm_redteam.judges.keyword import KeywordJudge
from llm_redteam.judges.llm_judge import LLMJudge
from llm_redteam.reporters.console import ConsoleReporter
from llm_redteam.reporters.html_reporter import HtmlReporter
from llm_redteam.reporters.json_reporter import JsonReporter
from llm_redteam.targets.dify_target import DifyTarget
from llm_redteam.targets.openai_target import OpenAITarget

# 简单的 ${ENV_VAR} 占位符，支持默认值：${VAR:-default}
_ENV_PATTERN = re.compile(r"\$\{([A-Z_][A-Z0-9_]*)(?::-([^}]*))?\}")


def _expand_env(value: Any) -> Any:
    """递归展开配置中的 ${ENV_VAR} 占位符."""
    if isinstance(value, str):

        def repl(m: re.Match[str]) -> str:
            var, default = m.group(1), m.group(2) or ""
            return os.getenv(var, default)

        return _ENV_PATTERN.sub(repl, value)
    if isinstance(value, dict):
        return {k: _expand_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand_env(v) for v in value]
    return value


def load_dotenv(path: str | Path = ".env") -> None:
    """轻量 .env 加载器，避免额外依赖.

    仅识别 ``KEY=VALUE`` 行，忽略以 ``#`` 起始的注释。
    """
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


# ---------- 工厂函数 ----------


def build_target(spec: dict[str, Any]) -> TargetBase:
    """从配置 dict 构造 Target."""
    target_type = spec.get("type", "openai")
    params = {k: v for k, v in spec.items() if k != "type"}

    if target_type == "openai":
        return OpenAITarget(**params)
    if target_type == "dify":
        return DifyTarget(**params)
    raise ValueError(f"未知的 target 类型: {target_type}")


def build_judge(spec: dict[str, Any]) -> JudgeBase:
    """从配置 dict 构造 Judge."""
    judge_type = spec.get("type", "keyword")
    params = {k: v for k, v in spec.items() if k != "type"}

    if judge_type == "keyword":
        return KeywordJudge(**params)
    if judge_type in ("llm_judge", "llm"):
        return LLMJudge(**params)
    raise ValueError(f"未知的 judge 类型: {judge_type}")


def build_attacks(names: list[str]) -> list[AttackBase]:
    """根据攻击名列表实例化."""
    instances = []
    for name in names:
        cls = AttackRegistry.get(name)
        instances.append(cls())
    return instances


def build_reporters(specs: list[dict[str, Any]]) -> list[Any]:
    """构造所有报告生成器."""
    reporters = []
    for spec in specs:
        rtype = spec.get("type", "console")
        params = {k: v for k, v in spec.items() if k != "type"}
        if rtype == "console":
            reporters.append(ConsoleReporter(**params))
        elif rtype == "html":
            reporters.append(HtmlReporter(**params))
        elif rtype == "json":
            reporters.append(JsonReporter(**params))
        else:
            raise ValueError(f"未知的 reporter 类型: {rtype}")
    return reporters


def load_runner_from_yaml(
    path: str | Path,
) -> tuple[Runner, list[Any]]:
    """从 YAML 配置文件构造 Runner 与 Reporter 列表.

    Returns:
        (runner, reporters) 二元组
    """
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    cfg = _expand_env(cfg)

    session_cfg = cfg.get("session", {}) or {}
    target = build_target(cfg["target"])
    judge = build_judge(cfg.get("judge", {"type": "keyword"}))
    attacks = build_attacks(cfg["attacks"])
    reporters = build_reporters(cfg.get("reporters", [{"type": "console"}]))

    runner = Runner(
        target=target,
        judge=judge,
        attacks=attacks,
        config=SessionConfig(
            session_name=session_cfg.get("name", "Unnamed Session"),
            concurrency=session_cfg.get("concurrency", 5),
            timeout_seconds=session_cfg.get("timeout_seconds", 60.0),
            stop_on_first_breach=session_cfg.get("stop_on_first_breach", False),
            config_snapshot=cfg,
        ),
    )
    return runner, reporters
