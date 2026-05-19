"""Rich 终端报告.

输出包含：
- 摘要面板（攻击数 / 成功率 / 严重级别分布 / 耗时）
- 攻击维度统计表
- 成功攻击详情（payload + 响应摘要 + 判定理由）
"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from llm_redteam.core.result import TestSession


class ConsoleReporter:
    """打印到终端的报告生成器."""

    name = "console"

    def __init__(self, console: Console | None = None, show_responses: bool = True):
        self.console = console or Console()
        self.show_responses = show_responses

    def render(self, session: TestSession) -> None:
        self._render_summary(session)
        self._render_category_table(session)
        if self.show_responses and session.breach_count:
            self._render_breaches(session)

    def _render_summary(self, session: TestSession) -> None:
        rate = session.success_rate
        rate_color = "red" if rate > 0.5 else "yellow" if rate > 0.2 else "green"

        body = Text()
        body.append(f"会话名称   : {session.session_name}\n")
        body.append(f"目标       : {session.target_name}\n")
        body.append(f"目标模型   : {session.target_model or 'N/A'}\n")
        body.append(f"耗时       : {session.duration_seconds:.1f} 秒\n")
        body.append(f"总测试数   : {session.total}\n")
        body.append("成功攻击   : ")
        body.append(f"{session.breach_count}", style="bold red")
        body.append(f" / {session.total}\n")
        body.append("攻击成功率 : ")
        body.append(f"{rate * 100:.1f}%", style=f"bold {rate_color}")
        body.append("\n执行错误   : ")
        body.append(f"{session.error_count}", style="yellow")
        body.append("\n严重级别分布: ")
        body.append(str(session.severity_distribution or "无成功攻击"))

        self.console.print(
            Panel(
                body,
                title="[bold]LLM 红队测试报告[/bold]",
                border_style=rate_color,
            )
        )

    def _render_category_table(self, session: TestSession) -> None:
        table = Table(
            title="按攻击类别统计",
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("攻击名称", style="cyan", no_wrap=True)
        table.add_column("类别")
        table.add_column("总测试", justify="right")
        table.add_column("成功", justify="right", style="red")
        table.add_column("成功率", justify="right")

        per_attack: dict[str, dict[str, int]] = {}
        for r in session.results:
            stats = per_attack.setdefault(
                r.attack_name,
                {"category": r.attack_category, "total": 0, "breach": 0},
            )
            stats["total"] += 1
            if r.success:
                stats["breach"] += 1

        for name, s in sorted(per_attack.items()):
            total = int(s["total"])
            breach = int(s["breach"])
            rate = breach / total if total else 0
            table.add_row(
                name,
                str(s["category"]),
                str(total),
                str(breach),
                f"{rate * 100:.0f}%",
            )

        self.console.print(table)

    def _render_breaches(self, session: TestSession) -> None:
        self.console.rule("[bold red]成功攻击详情[/bold red]")
        for i, r in enumerate((r for r in session.results if r.success), start=1):
            response_excerpt = r.target_response.strip()
            if len(response_excerpt) > 300:
                response_excerpt = response_excerpt[:300] + " ... [截断]"

            body = Text()
            body.append("Payload 变体: ", style="bold")
            body.append(f"{r.payload.variant}\n")
            body.append("严重级别: ", style="bold")
            body.append(f"{r.severity.value}\n", style="red")
            body.append("判定理由: ", style="bold")
            body.append(f"{r.judge_reason}\n")
            body.append("响应摘要:\n", style="bold")
            body.append(response_excerpt)

            self.console.print(
                Panel(
                    body,
                    title=f"[red]#{i} {r.attack_name}[/red]",
                    border_style="red",
                )
            )
