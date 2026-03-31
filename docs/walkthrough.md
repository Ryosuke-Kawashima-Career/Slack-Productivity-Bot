# Walkthrough: Slack Productivity Bot

## Overview

This document records what was implemented at each step, the reasoning behind key decisions, and the test results.

References: `specs/plan.md`, `specs/requirements.md`, `specs/user_story.md`

---

## Architecture

```mermaid
flowchart LR
    CSV[employees.csv] --> DL[data_loader.py]
    DL --> AN[analyzer.py\nClaude API]
    AN --> NO[notifier.py\nSlack API]
    NO --> DM[Employee DM]
    NO --> CH[#general channel]
```

---

## Step 1 — Project Scaffold ✅

**Files created:** `requirements.txt`, `.env`

### What was done

- Created `src/`, `data/`, `tests/`, `docs/` directories.
- Pinned the four runtime dependencies in `requirements.txt`.
- Created `.env` with placeholder keys; `.env` is listed in `.gitignore` so secrets are never committed.

### `requirements.txt`

```text
anthropic>=0.25.0
slack-sdk>=3.27.0
python-dotenv>=1.0.0
pytest>=8.0.0
```

---

## Step 2 — Data Model ✅

**Files created:** `src/models.py`

### What was done

Three dataclasses form the type contract that flows through the entire pipeline:

| Class | Role |
|---|---|
| `Metrics` | Raw KPIs loaded from CSV |
| `Employee` | Identity + metrics + reporting period |
| `Report` | LLM output (summary, bottlenecks, suggestions) attached to an employee |

Dataclasses were chosen over plain dicts for explicit field names and IDE autocompletion without adding a dependency.

---

## Step 3 — Data Loader ✅

**Files created:** `src/data_loader.py`, `data/employees.csv`, `tests/test_data_loader.py`

### What was done

- `load_employees(path)` reads a CSV with `csv.DictReader` and maps each row to an `Employee` object.
- Required columns are validated at load time; a `ValueError` with a clear message is raised if any are missing.
- Five sample employees are included in `data/employees.csv` covering a spread of performance profiles.

### Sample Input

```text
employee_id,employee_name,slack_user_id,tasks_completed,tasks_overdue,avg_response_time_hours,resolution_rate,period
E001,Alice Johnson,U0123456789,42,3,1.5,0.93,2026-W13
E002,Bob Smith,U0234567890,28,8,4.2,0.78,2026-W13
E003,Carol White,U0345678901,55,1,0.9,0.98,2026-W13
E004,David Lee,U0456789012,19,12,6.1,0.61,2026-W13
E005,Eva Martinez,U0567890123,37,5,2.3,0.87,2026-W13
```

### Tests

| Test | What it checks |
|---|---|
| `test_load_employees_returns_correct_count` | Correct number of rows parsed |
| `test_load_employees_maps_fields_correctly` | All fields map to the right dataclass attributes |
| `test_load_employees_raises_on_missing_columns` | `ValueError` raised with informative message |
| `test_load_employees_raises_on_missing_file` | `FileNotFoundError` raised for bad path |

```text
tests/test_data_loader.py::test_load_employees_returns_correct_count      PASSED
tests/test_data_loader.py::test_load_employees_maps_fields_correctly      PASSED
tests/test_data_loader.py::test_load_employees_raises_on_missing_columns  PASSED
tests/test_data_loader.py::test_load_employees_raises_on_missing_file     PASSED
```

---

## Step 4 — Analyzer (Claude API) ✅

**Files created:** `src/analyzer.py`, `tests/test_analyzer.py`

### What was done

- `generate_report(employee, client)` builds a structured prompt, calls `claude-sonnet-4-6`, and parses the response into a `Report`.
- The system prompt enforces a fixed `## Summary / ## Bottlenecks / ## Suggestions` structure so the regex parser is simple and deterministic.
- The `client` parameter defaults to `anthropic.Anthropic()` but can be injected, enabling mock-based unit tests without real API calls.

### Prompt Design

**System prompt:**

```text
You are an HR productivity analyst. Given an employee's performance metrics,
write a concise report with exactly three sections using these headers:

## Summary
## Bottlenecks
## Suggestions

Be specific and grounded in the numbers provided.
```

**User prompt (example for Alice):**

```text
Employee: Alice Johnson
Period: 2026-W13
Tasks Completed: 42
Tasks Overdue: 3
Avg Response Time: 1.5h
Resolution Rate: 93%
```

**Mocked LLM response used in tests:**

```text
## Summary
Alice completed 42 tasks with a 93% resolution rate, demonstrating strong productivity.
Her average response time of 1.5h is well within acceptable range.

## Bottlenecks
- 3 overdue tasks may indicate occasional priority misalignment.
- Peak workload periods could be causing minor delays.

## Suggestions
- Review overdue tasks weekly to catch blockers early.
- Consider time-boxing complex tickets to reduce overruns.
- Share workload patterns with the team lead during stand-ups.
```

### Tests

| Test | What it checks |
|---|---|
| `test_generate_report_returns_report_with_all_fields` | `Report` has non-empty summary, lists for bottlenecks and suggestions |
| `test_generate_report_parses_bottlenecks_correctly` | Correct number of bullets extracted; content matches |
| `test_generate_report_parses_suggestions_correctly` | All 3 suggestion bullets extracted |
| `test_parse_response_handles_missing_section` | Returns empty lists when a section is absent (no crash) |
| `test_claude_api_called_with_correct_model` | `claude-sonnet-4-6` is passed to the API |

```text
tests/test_analyzer.py::test_generate_report_returns_report_with_all_fields  PASSED
tests/test_analyzer.py::test_generate_report_parses_bottlenecks_correctly    PASSED
tests/test_analyzer.py::test_generate_report_parses_suggestions_correctly    PASSED
tests/test_analyzer.py::test_parse_response_handles_missing_section          PASSED
tests/test_analyzer.py::test_claude_api_called_with_correct_model            PASSED
```

---

## Step 5 — Notifier (Slack API) ✅

**Files created:** `src/notifier.py`, `tests/test_notifier.py`

### What was done

- `send_dm(client, report)` builds a Block Kit message (header, metrics grid, bottleneck list, suggestion list) and posts it to the employee's Slack user ID.
- `send_channel_summary(client, reports, channel)` computes team-wide averages and posts a single aggregated message — no individual employee data is included (satisfies AC-05).
- `SlackApiError` is caught and logged in both functions; a failure for one employee does not crash the pipeline.

### Slack DM Block Kit structure

```text
[Header]    "Performance Report — 2026-W13"
[Section]   LLM-generated summary paragraph
[Divider]
[Fields]    Tasks Completed | Tasks Overdue | Avg Response Time | Resolution Rate
[Divider]
[Section]   Bottlenecks bullet list
[Section]   Suggestions bullet list
```

### Tests

| Test | What it checks |
|---|---|
| `test_send_dm_calls_slack_api` | `chat_postMessage` called with correct channel and blocks |
| `test_send_dm_logs_error_on_slack_failure` | `SlackApiError` is swallowed, not re-raised |
| `test_send_channel_summary_posts_to_correct_channel` | Summary posted to the configured channel ID |
| `test_send_channel_summary_aggregates_metrics` | Avg tasks computed correctly across employees |
| `test_send_channel_summary_logs_error_on_slack_failure` | `SlackApiError` on channel post is swallowed |

```text
tests/test_notifier.py::test_send_dm_calls_slack_api                          PASSED
tests/test_notifier.py::test_send_dm_logs_error_on_slack_failure              PASSED
tests/test_notifier.py::test_send_channel_summary_posts_to_correct_channel    PASSED
tests/test_notifier.py::test_send_channel_summary_aggregates_metrics          PASSED
tests/test_notifier.py::test_send_channel_summary_logs_error_on_slack_failure PASSED
```

---

## Step 6 — Main Pipeline ✅

**Files created:** `src/main.py`

### What was done

- `main.py` orchestrates the full pipeline: load → analyze → DM each employee → post channel summary.
- `load_dotenv()` is called before any client is instantiated, so `.env` values are always available.
- Load-stage errors (`FileNotFoundError`, `ValueError`) exit immediately with a clear log message.
- Per-employee analyzer errors are caught individually; the pipeline continues with remaining employees.
- Channel summary is only posted if at least one report was generated successfully.

### Pipeline flow

```text
load_dotenv()
    ↓
load_employees(data_file)   ← exit on FileNotFoundError / ValueError
    ↓
for each employee:
    generate_report(employee)   ← log + skip on exception
    send_dm(slack_client, report)
    ↓
send_channel_summary(slack_client, reports, channel)
```

### How to run

```bash
# 1. Fill in .env with real credentials
# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the pipeline
python -m src.main
```

Expected output:

```text
INFO Loading employees from data/employees.csv
INFO Loaded 5 employees
INFO Generating report for Alice Johnson ...
INFO DM sent to Alice Johnson (U0123456789)
INFO Generating report for Bob Smith ...
INFO DM sent to Bob Smith (U0234567890)
INFO Generating report for Carol White ...
INFO DM sent to Carol White (U0345678901)
INFO Generating report for David Lee ...
INFO DM sent to David Lee (U0456789012)
INFO Generating report for Eva Martinez ...
INFO DM sent to Eva Martinez (U0567890123)
INFO Channel summary posted to C0000000000
INFO Done. 5 reports sent.
```

---

## Full Test Run ✅

```text
============================= test session starts =============================
platform win32 -- Python 3.14.0, pytest-9.0.2, pluggy-1.6.0 -- C:\Python314\python.exe
rootdir: D:\Prototypes\Slack-Productivity-Bot
collected 14 items

tests/test_analyzer.py::test_generate_report_returns_report_with_all_fields  PASSED [  7%]
tests/test_analyzer.py::test_generate_report_parses_bottlenecks_correctly    PASSED [ 14%]
tests/test_analyzer.py::test_generate_report_parses_suggestions_correctly    PASSED [ 21%]
tests/test_analyzer.py::test_parse_response_handles_missing_section          PASSED [ 28%]
tests/test_analyzer.py::test_claude_api_called_with_correct_model            PASSED [ 35%]
tests/test_data_loader.py::test_load_employees_returns_correct_count         PASSED [ 42%]
tests/test_data_loader.py::test_load_employees_maps_fields_correctly         PASSED [ 50%]
tests/test_data_loader.py::test_load_employees_raises_on_missing_columns     PASSED [ 57%]
tests/test_data_loader.py::test_load_employees_raises_on_missing_file        PASSED [ 64%]
tests/test_notifier.py::test_send_dm_calls_slack_api                         PASSED [ 71%]
tests/test_notifier.py::test_send_dm_logs_error_on_slack_failure             PASSED [ 78%]
tests/test_notifier.py::test_send_channel_summary_posts_to_correct_channel   PASSED [ 85%]
tests/test_notifier.py::test_send_channel_summary_aggregates_metrics         PASSED [ 92%]
tests/test_notifier.py::test_send_channel_summary_logs_error_on_slack_failure PASSED [100%]

============================= 14 passed in 1.34s ==============================
```

---

## Step 7 — Integration Test ✅

**Run date:** 2026-03-31
**Command:** `python -m src.main`

### Actual Output

```text
INFO Loading employees from data/employees.csv
INFO Loaded 5 employees
INFO Generating report for Alice Johnson ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to Alice Johnson: token_expired
INFO Generating report for Bob Smith ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to Bob Smith: token_expired
INFO Generating report for Carol White ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to Carol White: token_expired
INFO Generating report for David Lee ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to David Lee: token_expired
INFO Generating report for Eva Martinez ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to Eva Martinez: token_expired
ERROR Failed to post channel summary: token_expired
INFO Done. 5 reports sent.
```

### Result Summary

| Stage | Status | Detail |
|---|---|---|
| Load employees | ✅ Pass | 5 employees loaded from CSV |
| Claude API (per employee) | ✅ Pass | All 5 reports generated via `claude-sonnet-4-6` |
| Slack DMs | ❌ Fail | `token_expired` on all 5 employees |
| Slack channel summary | ❌ Fail | `token_expired` |

### Root Cause

The `SLACK_BOT_TOKEN` in `.env` is an expired rotating user token (`xoxe.xoxp-1-...`). The Slack API rejects it with `token_expired`.

`ANTHROPIC_API_KEY` was set as a system environment variable (not in `.env`), which is why the Claude API stage succeeded.

### Remaining Checklist

- [x] Refresh the Slack Bot Token — updated to `xoxb-...` bot token in `.env`
- [x] Replace placeholder `slack_user_id` values in `data/employees.csv` with real Slack user IDs
- [x] Ensure the bot has been invited to `C0AP302AKMM` (`/invite @<bot-name>` in that channel)
- [x] Re-run `python -m src.main` — all 3 DMs delivered, channel summary posted

---

### Run 2 — 2026-03-31 (fresh bot token)

```text
INFO Loading employees from data/employees.csv
INFO Loaded 5 employees
INFO Generating report for Alice Johnson ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to Alice Johnson: channel_not_found
INFO Generating report for Bob Smith ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to Bob Smith: channel_not_found
INFO Generating report for Carol White ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to Carol White: channel_not_found
INFO Generating report for David Lee ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to David Lee: channel_not_found
INFO Generating report for Eva Martinez ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
ERROR Failed to send DM to Eva Martinez: channel_not_found
ERROR Failed to post channel summary: not_in_channel
INFO Done. 5 reports sent.
```

| Stage | Status | Detail |
|---|---|---|
| Load employees | ✅ Pass | 5 employees loaded |
| Claude API | ✅ Pass | All 5 reports generated |
| Slack DMs | ❌ Fail | `channel_not_found` — placeholder user IDs in `employees.csv` |
| Slack channel summary | ❌ Fail | `not_in_channel` — bot not invited to `C0AP302AKMM` |

**Remaining blockers:**
1. Replace `U0123456789` etc. in `data/employees.csv` with real workspace user IDs
2. Run `/invite @<bot-name>` in the general channel (`C0AP302AKMM`)

---

### Run 3 — 2026-03-31 ✅ Full success

```text
INFO Loading employees from data/employees.csv
INFO Loaded 3 employees
INFO Generating report for Alice Johnson ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
INFO DM sent to Alice Johnson (U0AP305JGNT)
INFO Generating report for Bob Smith ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
INFO DM sent to Bob Smith (U0APJDA2T26)
INFO Generating report for Carol White ...
INFO HTTP Request: POST https://api.anthropic.com/v1/messages "HTTP/1.1 200 OK"
INFO DM sent to Carol White (U0APJD7558A)
INFO Channel summary posted to C0AP302AKMM
INFO Done. 3 reports sent.
```

| Stage | Status | Detail |
|---|---|---|
| Load employees | ✅ Pass | 3 employees loaded from updated CSV |
| Claude API | ✅ Pass | All 3 reports generated via `claude-sonnet-4-6` |
| Slack DMs | ✅ Pass | DMs delivered to all 3 real user IDs |
| Slack channel summary | ✅ Pass | Aggregated summary posted to `C0AP302AKMM` |

---

## Final Directory Structure

```text
Slack-Productivity-Bot/
├── src/
│   ├── __init__.py
│   ├── main.py          ← pipeline entry point
│   ├── data_loader.py   ← CSV → list[Employee]
│   ├── analyzer.py      ← Employee → Report (Claude API)
│   ├── notifier.py      ← Report → Slack DM + channel summary
│   └── models.py        ← Metrics, Employee, Report dataclasses
├── data/
│   └── employees.csv    ← 5 sample employees
├── tests/
│   ├── __init__.py
│   ├── test_data_loader.py  ← 4 tests ✅
│   ├── test_analyzer.py     ← 5 tests ✅
│   └── test_notifier.py     ← 5 tests ✅
├── docs/
│   └── walkthrough.md   ← this file
├── specs/
│   ├── user_story.md
│   ├── requirements.md
│   └── plan.md
├── README.md
├── .env                 ← secrets (gitignored)
├── .gitignore
└── requirements.txt
```
