"""Typer 命令行入口.

子命令：
- ``list-attacks`` - 列出所有已注册的攻击插件
- ``run --config <file>`` - 按 YAML 配置执行一次完整测试
- ``version`` - 显示版本
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from llm_redteam import __version__
from llm_redteam import attacks as _attacks  # noqa: F401  # 触发自动注册
from llm_redteam.config import load_dotenv, load_runner_from_yaml
from llm_redteam.core.attack import AttackRegistry

app = typer.Typer(
    name="llm-redteam",
    help="基于多攻击策略的大语言模型应用安全测试系统",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


@app.command("version")
def cmd_version() -> None:
    """显示版本号."""
    console.print(f"llm-redteam [bold cyan]{__version__}[/bold cyan]")


@app.command("list-attacks")
def cmd_list_attacks(
    category: Annotated[
        str | None,
        typer.Option("--category", "-c", help="按类别过滤"),
    ] = None,
) -> None:
    """列出所有已注册的攻击插件."""
    table = Table(title="已注册攻击插件", header_style="bold cyan")
    table.add_column("名称", style="cyan")
    table.add_column("类别")
    table.add_column("严重级别")
    table.add_column("描述")

    for name, cls in sorted(AttackRegistry.list_all().items()):
        if category and cls.category.value != category:
            continue
        table.add_row(
            name,
            cls.category.value,
            cls.severity.value,
            cls.description,
        )
    console.print(table)


@app.command("run")
def cmd_run(
    config: Annotated[
        Path,
        typer.Option(
            "--config",
            "-c",
            exists=True,
            readable=True,
            help="YAML 配置文件路径",
        ),
    ],
    env_file: Annotated[
        Path,
        typer.Option("--env", help=".env 文件路径（不存在则忽略）"),
    ] = Path(".env"),
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="启用 DEBUG 日志"),
    ] = False,
) -> None:
    """按配置执行一次完整红队测试."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    )
    # --verbose 仅放开本项目日志；第三方库(httpx/httpcore/asyncio)始终静音，
    # 否则 DEBUG 模式会被上千行 HTTP 连接日志淹没。
    logging.getLogger("llm_redteam").setLevel(logging.DEBUG if verbose else logging.INFO)
    for _noisy in ("httpx", "httpcore", "asyncio"):
        logging.getLogger(_noisy).setLevel(logging.WARNING)
    load_dotenv(env_file)

    runner, reporters = load_runner_from_yaml(config)
    console.print(
        f"[bold]启动测试[/bold] · 目标: {runner.target.name} · 攻击插件: {len(runner.attacks)}"
    )

    async def _run() -> None:
        try:
            session = await runner.run()
        finally:
            await runner.target.aclose()
            await runner.judge.aclose()

        for reporter in reporters:
            out = reporter.render(session)
            if out:
                console.print(f"[green]报告已写入[/green]: {out}")

    asyncio.run(_run())


def main() -> None:
    """uv tool / 直接调用入口."""
    app()


if __name__ == "__main__":
    main()
