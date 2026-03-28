import logging
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from src.models import Report

logger = logging.getLogger(__name__)


def _dm_blocks(report: Report) -> list:
    """Build Slack Block Kit blocks for an employee DM."""
    m = report.employee.metrics
    blocks = [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": f"Performance Report — {report.employee.period}"},
        },
        {
            "type": "section",
            "text": {"type": "mrkdwn", "text": report.summary},
        },
        {"type": "divider"},
        {
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*Tasks Completed:*\n{m.tasks_completed}"},
                {"type": "mrkdwn", "text": f"*Tasks Overdue:*\n{m.tasks_overdue}"},
                {"type": "mrkdwn", "text": f"*Avg Response Time:*\n{m.avg_response_time_hours}h"},
                {"type": "mrkdwn", "text": f"*Resolution Rate:*\n{m.resolution_rate:.0%}"},
            ],
        },
        {"type": "divider"},
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "*Bottlenecks:*\n" + "\n".join(f"• {b}" for b in report.bottlenecks),
            },
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "*Suggestions:*\n" + "\n".join(f"• {s}" for s in report.suggestions),
            },
        },
    ]
    return blocks


def send_dm(client: WebClient, report: Report) -> None:
    """Send a personalized performance report DM to the employee."""
    try:
        client.chat_postMessage(
            channel=report.employee.slack_user_id,
            blocks=_dm_blocks(report),
            text=f"Performance report for {report.employee.period}",  # fallback text
        )
        logger.info("DM sent to %s (%s)", report.employee.employee_name, report.employee.slack_user_id)
    except SlackApiError as e:
        logger.error(
            "Failed to send DM to %s: %s",
            report.employee.employee_name,
            e.response["error"],
        )


def send_channel_summary(client: WebClient, reports: list, channel: str) -> None:
    """Post an aggregated team summary to the general channel."""
    total = len(reports)
    avg_completed = sum(r.employee.metrics.tasks_completed for r in reports) / total
    avg_overdue = sum(r.employee.metrics.tasks_overdue for r in reports) / total
    avg_resolution = sum(r.employee.metrics.resolution_rate for r in reports) / total
    period = reports[0].employee.period if reports else "N/A"

    blocks = [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": f"Team Performance Summary — {period}"},
        },
        {
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*Team Size:*\n{total}"},
                {"type": "mrkdwn", "text": f"*Avg Tasks Completed:*\n{avg_completed:.1f}"},
                {"type": "mrkdwn", "text": f"*Avg Tasks Overdue:*\n{avg_overdue:.1f}"},
                {"type": "mrkdwn", "text": f"*Avg Resolution Rate:*\n{avg_resolution:.0%}"},
            ],
        },
        {
            "type": "context",
            "elements": [
                {"type": "mrkdwn", "text": "Individual reports have been sent to each team member via DM."}
            ],
        },
    ]

    try:
        client.chat_postMessage(
            channel=channel,
            blocks=blocks,
            text=f"Team performance summary for {period}",
        )
        logger.info("Channel summary posted to %s", channel)
    except SlackApiError as e:
        logger.error("Failed to post channel summary: %s", e.response["error"])
