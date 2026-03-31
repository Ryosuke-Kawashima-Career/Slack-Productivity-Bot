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

## Slack App Setup

### 1. Create the Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps) and click **Create New App → From scratch**.
2. Give it a name (e.g. `Productivity Bot`) and select your workspace.

### 2. Configure Bot Token Scopes

In the left sidebar go to **OAuth & Permissions → Scopes → Bot Token Scopes** and add:

| Scope | Purpose |
|---|---|
| `chat:write` | Send DMs and post to channels |
| `im:write` | Open DM channels with users |

### 3. Install the App and Get the Bot Token

1. Scroll up on the **OAuth & Permissions** page and click **Install to Workspace**.
2. Approve the permissions.
3. Copy the **Bot User OAuth Token** (`xoxb-...`) — this is your `SLACK_BOT_TOKEN`.

### 4. Invite the Bot to the Target Channel

The bot must be a member of the channel it posts the team summary to.

In Slack, open the target channel and type:

```
/invite @<your-bot-name>
```

Confirm the invite. The bot can now post to that channel.

### 5. Get the Channel ID

The channel ID starts with `C` (e.g. `C0AP302AKMM`). Find it by:

- Opening the channel in a browser — the ID is the last segment of the URL:
  `https://app.slack.com/client/T.../C0AP302AKMM`
- Or right-clicking the channel name → **Copy link** and extracting the `C...` part.

---

## Getting Member User IDs

Each row in `employees.csv` requires a `slack_user_id` — a workspace-unique identifier that starts with `U` (e.g. `U0AP305JGNT`).

### Method A — Slack UI (one person at a time)

1. Click the member's name anywhere in Slack to open their profile.
2. Click the **⋮ (More)** button in the top-right of the profile panel.
3. Select **Copy member ID**.
4. Paste the `U...` value into the `slack_user_id` column in `employees.csv`.

### Method B — Slack API (all members at once)

Run the following command with your bot token to list all workspace members and their IDs:

```bash
curl -s -H "Authorization: Bearer xoxb-your-token" \
  "https://slack.com/api/users.list" \
  | python -m json.tool \
  | grep -E '"id"|"real_name"'
```

Each pair of lines gives you the `U...` ID and the display name:

```
"id": "U0AP305JGNT",
"real_name": "Alice Johnson",
```

---

## Setup

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. Configure environment variables**

Fill in `.env` with the credentials obtained above:

```
SLACK_BOT_TOKEN=xoxb-your-token-here
SLACK_GENERAL_CHANNEL=C0000000000
ANTHROPIC_API_KEY=sk-ant-your-key-here
DATA_FILE=data/employees.csv
```

**3. Prepare employee data**

Edit `data/employees.csv` with your team's data (see [Getting Member User IDs](#getting-member-user-ids) above for the `slack_user_id` values):

```
employee_id,employee_name,slack_user_id,tasks_completed,tasks_overdue,avg_response_time_hours,resolution_rate,period
E001,Alice Johnson,U0AP305JGNT,42,3,1.5,0.93,2026-W13
```

| Column | Type | Description |
|---|---|---|
| `employee_id` | string | Unique employee identifier |
| `employee_name` | string | Display name |
| `slack_user_id` | string | Slack member ID starting with `U` |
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
