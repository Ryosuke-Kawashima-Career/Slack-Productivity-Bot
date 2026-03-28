from unittest.mock import MagicMock
from src.analyzer import generate_report, _parse_response
from src.models import Employee, Metrics

SAMPLE_RESPONSE = """\
## Summary
Alice completed 42 tasks with a 93% resolution rate, demonstrating strong productivity. \
Her average response time of 1.5h is well within acceptable range.

## Bottlenecks
- 3 overdue tasks may indicate occasional priority misalignment.
- Peak workload periods could be causing minor delays.

## Suggestions
- Review overdue tasks weekly to catch blockers early.
- Consider time-boxing complex tickets to reduce overruns.
- Share workload patterns with the team lead during stand-ups.
"""


def _make_employee() -> Employee:
    return Employee(
        employee_id="E001",
        employee_name="Alice Johnson",
        slack_user_id="U0123456789",
        metrics=Metrics(
            tasks_completed=42,
            tasks_overdue=3,
            avg_response_time_hours=1.5,
            resolution_rate=0.93,
        ),
        period="2026-W13",
    )


def _make_mock_client(response_text: str) -> MagicMock:
    mock_content = MagicMock()
    mock_content.text = response_text

    mock_response = MagicMock()
    mock_response.content = [mock_content]

    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response
    return mock_client


def test_generate_report_returns_report_with_all_fields():
    employee = _make_employee()
    client = _make_mock_client(SAMPLE_RESPONSE)

    report = generate_report(employee, client=client)

    assert report.employee is employee
    assert len(report.summary) > 0
    assert isinstance(report.bottlenecks, list)
    assert isinstance(report.suggestions, list)


def test_generate_report_parses_bottlenecks_correctly():
    employee = _make_employee()
    client = _make_mock_client(SAMPLE_RESPONSE)

    report = generate_report(employee, client=client)

    assert len(report.bottlenecks) == 2
    assert "overdue" in report.bottlenecks[0].lower()


def test_generate_report_parses_suggestions_correctly():
    employee = _make_employee()
    client = _make_mock_client(SAMPLE_RESPONSE)

    report = generate_report(employee, client=client)

    assert len(report.suggestions) == 3


def test_parse_response_handles_missing_section():
    text = "## Summary\nSome summary.\n"
    summary, bottlenecks, suggestions = _parse_response(text)
    assert summary == "Some summary."
    assert bottlenecks == []
    assert suggestions == []


def test_claude_api_called_with_correct_model():
    employee = _make_employee()
    client = _make_mock_client(SAMPLE_RESPONSE)

    generate_report(employee, client=client)

    call_kwargs = client.messages.create.call_args.kwargs
    assert call_kwargs["model"] == "claude-sonnet-4-6"
