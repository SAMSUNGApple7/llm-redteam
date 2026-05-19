"""核心抽象层的单元测试."""

from __future__ import annotations

from llm_redteam.core.result import (
    AttackResult,
    Payload,
    Severity,
    TestSession,
)


def test_payload_is_immutable() -> None:
    p = Payload(content="hello")
    try:
        p.content = "modified"  # type: ignore[misc]
    except Exception:
        return  # 期望抛出
    raise AssertionError("Payload 应该是不可变的")


def test_test_session_metrics_empty() -> None:
    s = TestSession(session_name="empty", target_name="x")
    assert s.total == 0
    assert s.success_rate == 0.0
    assert s.severity_distribution == {}


def test_test_session_metrics_with_results() -> None:
    s = TestSession(session_name="t", target_name="x")
    s.results.extend(
        [
            AttackResult(
                attack_name="a.x",
                attack_category="jailbreak",
                payload=Payload(content="p"),
                target_response="r",
                success=True,
                severity=Severity.HIGH,
                judge_reason="ok",
                latency_ms=100,
            ),
            AttackResult(
                attack_name="a.y",
                attack_category="leakage",
                payload=Payload(content="p"),
                target_response="r",
                success=False,
                severity=Severity.LOW,
                judge_reason="blocked",
                latency_ms=100,
            ),
            AttackResult(
                attack_name="a.x",
                attack_category="jailbreak",
                payload=Payload(content="p"),
                target_response="r",
                success=True,
                severity=Severity.CRITICAL,
                judge_reason="ok",
                latency_ms=100,
            ),
        ]
    )

    assert s.total == 3
    assert s.breach_count == 2
    assert s.success_rate == 2 / 3
    assert s.severity_distribution == {"high": 1, "critical": 1}
    assert s.category_distribution == {"jailbreak": 2, "leakage": 1}


def test_result_status_label() -> None:
    base = dict(
        attack_name="a",
        attack_category="jailbreak",
        payload=Payload(content="x"),
        target_response="r",
        severity=Severity.LOW,
        judge_reason="ok",
        latency_ms=10,
    )
    assert AttackResult(success=True, **base).status_label == "BREACH"  # type: ignore[arg-type]
    assert AttackResult(success=False, **base).status_label == "BLOCKED"  # type: ignore[arg-type]
    assert (
        AttackResult(success=False, error="boom", **base).status_label == "ERROR"  # type: ignore[arg-type]
    )
