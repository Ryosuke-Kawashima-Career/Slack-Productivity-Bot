# Slack Productivity Bot

A Slack notification bot for HR teams at an OTA (Online Travel Agency) that automatically analyzes employee performance, identifies bottlenecks, and delivers personalized productivity reports via Slack.

## Overview

HR staff run this bot to inform employees of their performance metrics and areas for improvement. The bot:

1. Loads employee KPIs from a CSV file
2. Calls the Claude API to generate a personalized summary, bottleneck analysis, and actionable suggestions for each employee
3. Sends each employee a private Slack DM with their report
4. Posts an anonymized team-level summary to the general channel

## Architecture

```
employees.csv → data_loader → analyzer (Claude API) → notifier (Slack API)
                                                              ↓           ↓
                                                        Employee DM   #general
```

## Requirements

- Python 3.10+
- A Slack workspace with a bot token (`xoxb-...`)
- An Anthropic API key

## Setup

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. Configure environment variables**

Copy `.env` and fill in your credentials:

```
SLACK_BOT_TOKEN=xoxb-your-token-here
SLACK_GENERAL_CHANNEL=C0000000000
ANTHROPIC_API_KEY=sk-ant-your-key-here
DATA_FILE=data/employees.csv
```

**3. Prepare employee data**

Edit `data/employees.csv` with your team's data:

```
employee_id,employee_name,slack_user_id,tasks_completed,tasks_overdue,avg_response_time_hours,resolution_rate,period
E001,Alice Johnson,U0123456789,42,3,1.5,0.93,2026-W13
```

| Column | Type | Description |
|---|---|---|
| `employee_id` | string | Unique employee identifier |
| `employee_name` | string | Display name |
| `slack_user_id` | string | Slack user ID (find via Slack profile → `...` → Copy member ID) |
| `tasks_completed` | int | Tasks completed in the period |
| `tasks_overdue` | int | Tasks not completed on time |
| `avg_response_time_hours` | float | Average ticket response time in hours |
| `resolution_rate` | float | Ratio of resolved tasks (0.0 – 1.0) |
| `period` | string | Reporting period, e.g. `2026-W13` |

## Run

```bash
python -m src.main
```

Expected output:

```
INFO Loading employees from data/employees.csv
INFO Loaded 5 employees
INFO Generating report for Alice Johnson ...
INFO DM sent to Alice Johnson (U0123456789)
...
INFO Channel summary posted to C0000000000
INFO Done. 5 reports sent.
```

## Test

```bash
python -m pytest tests/ -v
```

All 14 unit tests run without requiring real API credentials (Anthropic and Slack clients are mocked).

## Project Structure

```
Slack-Productivity-Bot/
├── src/
│   ├── main.py          # Pipeline entry point
│   ├── data_loader.py   # CSV → list[Employee]
│   ├── analyzer.py      # Employee → Report via Claude API
│   ├── notifier.py      # Report → Slack DM + channel summary
│   └── models.py        # Dataclasses: Metrics, Employee, Report
├── data/
│   └── employees.csv    # Input data
├── tests/               # Unit tests (14 total)
├── specs/               # User story, requirements, implementation plan
├── docs/
│   └── walkthrough.md   # Step-by-step implementation notes
├── .env                 # Secrets (not committed)
└── requirements.txt
```
