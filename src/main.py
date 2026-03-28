import logging
import os
import sys

import anthropic
from dotenv import load_dotenv
from slack_sdk import WebClient

from src.analyzer import generate_report
from src.data_loader import load_employees
from src.notifier import send_channel_summary, send_dm

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    load_dotenv()

    slack_token = os.environ.get("SLACK_BOT_TOKEN")
    general_channel = os.environ.get("SLACK_GENERAL_CHANNEL")
    data_file = os.environ.get("DATA_FILE", "data/employees.csv")

    if not slack_token or not general_channel:
        logger.error("SLACK_BOT_TOKEN and SLACK_GENERAL_CHANNEL must be set in .env")
        sys.exit(1)

    # Load
    logger.info("Loading employees from %s", data_file)
    try:
        employees = load_employees(data_file)
    except (FileNotFoundError, ValueError) as e:
        logger.error("Failed to load employees: %s", e)
        sys.exit(1)
    logger.info("Loaded %d employees", len(employees))

    # Analyze + Notify
    anthropic_client = anthropic.Anthropic()
    slack_client = WebClient(token=slack_token)
    reports = []

    for employee in employees:
        logger.info("Generating report for %s ...", employee.employee_name)
        try:
            report = generate_report(employee, client=anthropic_client)
            reports.append(report)
        except Exception as e:
            logger.error("Analyzer error for %s: %s", employee.employee_name, e)
            continue

        send_dm(slack_client, report)

    if not reports:
        logger.error("No reports generated; aborting channel summary.")
        sys.exit(1)

    # Channel summary
    send_channel_summary(slack_client, reports, general_channel)
    logger.info("Done. %d reports sent.", len(reports))


if __name__ == "__main__":
    main()
