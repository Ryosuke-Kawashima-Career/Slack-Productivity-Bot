import re
import anthropic
from src.models import Employee, Report

SYSTEM_PROMPT = """You are an HR productivity analyst. Given an employee's performance metrics, \
write a concise report with exactly three sections using these headers:

## Summary
(2–3 sentences)

## Bottlenecks
- bullet 1
- bullet 2
- bullet 3 (max)

## Suggestions
- bullet 1
- bullet 2
- bullet 3 (max)

Be specific and grounded in the numbers provided. Return only these three sections."""


def _build_user_prompt(employee: Employee) -> str:
    m = employee.metrics
    return (
        f"Employee: {employee.employee_name}\n"
        f"Period: {employee.period}\n"
        f"Tasks Completed: {m.tasks_completed}\n"
        f"Tasks Overdue: {m.tasks_overdue}\n"
        f"Avg Response Time: {m.avg_response_time_hours}h\n"
        f"Resolution Rate: {m.resolution_rate:.0%}"
    )


def _parse_response(text: str) -> tuple:
    """Extract summary, bottlenecks, and suggestions from the LLM response."""
    def extract_section(header: str) -> str:
        pattern = rf"## {header}\n(.*?)(?=\n## |\Z)"
        match = re.search(pattern, text, re.DOTALL)
        return match.group(1).strip() if match else ""

    def extract_bullets(section_text: str) -> list:
        return [
            line.lstrip("- ").strip()
            for line in section_text.splitlines()
            if line.strip().startswith("-")
        ]

    summary = extract_section("Summary")
    bottlenecks = extract_bullets(extract_section("Bottlenecks"))
    suggestions = extract_bullets(extract_section("Suggestions"))
    return summary, bottlenecks, suggestions


def generate_report(employee: Employee, client: anthropic.Anthropic = None) -> Report:
    """Call Claude API and return a Report for the given employee."""
    if client is None:
        client = anthropic.Anthropic()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": _build_user_prompt(employee)}],
    )

    raw_text = response.content[0].text
    summary, bottlenecks, suggestions = _parse_response(raw_text)

    return Report(
        employee=employee,
        summary=summary,
        bottlenecks=bottlenecks,
        suggestions=suggestions,
    )
