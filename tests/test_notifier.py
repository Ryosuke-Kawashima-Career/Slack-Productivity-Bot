from unittest.mock import MagicMock, call, patch
from slack_sdk.errors import SlackApiError
from src.models import Employee, Metrics, Report
from src.notifier import send_dm, send_channel_summary


def _make_report(name="Alice Johnson", slack_id="U0123456789", overdue=3) -> Report:
    employee = Employee(
        employee_id="E001",
        employee_name=name,
        slack_user_id=slack_id,
        metrics=Metrics(
            tasks_completed=42,
            tasks_overdue=overdue,
            avg_response_time_hours=1.5,
            resolution_rate=0.93,
        ),
        period="2026-W13",
    )
    return Report(
        employee=employee,
        summary="Alice performed well this week.",
        bottlenecks=["3 overdue tasks"],
        suggestions=["Review overdue tasks weekly"],
    )


def test_send_dm_calls_slack_api():
    client = MagicMock()
    report = _make_report()

    send_dm(client, report)

    client.chat_postMessage.assert_called_once()
    call_kwargs = client.chat_postMessage.call_args.kwargs
    assert call_kwargs["channel"] == "U0123456789"
    assert "blocks" in call_kwargs


def test_send_dm_logs_error_on_slack_failure():
    client = MagicMock()
    client.chat_postMessage.side_effect = SlackApiError(
        message="invalid_auth", response={"error": "invalid_auth"}
    )
    report = _make_report()

    # Should NOT raise — errors are logged, not propagated
    send_dm(client, report)


def test_send_channel_summary_posts_to_correct_channel():
    client = MagicMock()
    reports = [_make_report("Alice"), _make_report("Bob", slack_id="U999")]

    send_channel_summary(client, reports, channel="C0000000000")

    client.chat_postMessage.assert_called_once()
    call_kwargs = client.chat_postMessage.call_args.kwargs
    assert call_kwargs["channel"] == "C0000000000"


def test_send_channel_summary_aggregates_metrics():
    client = MagicMock()
    # Alice: 42 completed, Bob: 28 completed → avg = 35
    alice = _make_report("Alice")
    alice.employee.metrics.tasks_completed = 42
    bob = _make_report("Bob", slack_id="U999")
    bob.employee.metrics.tasks_completed = 28

    send_channel_summary(client, [alice, bob], channel="C0000000000")

    call_kwargs = client.chat_postMessage.call_args.kwargs
    blocks_text = str(call_kwargs["blocks"])
    assert "35.0" in blocks_text


def test_send_channel_summary_logs_error_on_slack_failure():
    client = MagicMock()
    client.chat_postMessage.side_effect = SlackApiError(
        message="channel_not_found", response={"error": "channel_not_found"}
    )
    reports = [_make_report()]

    # Should NOT raise
    send_channel_summary(client, reports, channel="C_BAD")
