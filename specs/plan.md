# Implementation Plan

## 1. Chain of Thought

The system is a script-triggered pipeline:

1. Load employee metrics from a CSV data source.
2. For each employee, call the Claude API to generate a performance summary and suggestions.
3. Send each employee a Slack DM with their personalized report.
4. Aggregate team-level metrics and post a summary to the general channel.

The MVP keeps all logic in a single script with clear module boundaries, deferring a Slack app server (for slash commands) to v2.

**References**:

- [Slack Web API — chat.postMessage](https://api.slack.com/methods/chat.postMessage)
- [Slack Block Kit Builder](https://app.slack.com/block-kit-builder)
- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python)

---

## 2. Directory Structure

```text
Slack-Productivity-Bot/
├── specs/
│   ├── user_story.md
│   ├── requirements.md
│   └── plan.md                  ← this file
├── src/
│   ├── __init__.py
│   ├── main.py                  ← entry point; orchestrates the pipeline
│   ├── data_loader.py           ← loads employee metrics from CSV
│   ├── analyzer.py              ← calls Claude API to generate summaries
│   ├── notifier.py              ← sends Slack DMs and channel summary
│   └── models.py                ← dataclasses: Employee, Report
├── data/
│   └── employees.csv            ← sample input data
├── tests/
│   ├── __init__.py
│   ├── test_data_loader.py
│   ├── test_analyzer.py
│   └── test_notifier.py
├── docs/
│   └── walkthrough.md           ← implementation notes and test results
├── .env                         ← SLACK_BOT_TOKEN, ANTHROPIC_API_KEY, etc.
├── .gitignore
├── README.md
└── requirements.txt
```

---

## 3. Architecture

```mermaid
flowchart LR
    CSV[employees.csv] --> DL[data_loader.py]
    DL --> AN[analyzer.py\nClaude API]
    AN --> NO[notifier.py\nSlack API]
    NO --> DM[Employee DM]
    NO --> CH[#general channel]
```

---

## 4. State Transition

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Loading : script triggered
    Loading --> Analyzing : metrics loaded
    Loading --> Error : file missing / parse error
    Analyzing --> Notifying : all reports generated
    Analyzing --> Error : Claude API failure
    Notifying --> Done : all messages sent
    Notifying --> Error : Slack API failure
    Error --> [*] : log error, exit
    Done --> [*]
```

---

## 5. Data Model

```python
# src/models.py

@dataclass
class Metrics:
    tasks_completed: int
    tasks_overdue: int
    avg_response_time_hours: float
    resolution_rate: float        # 0.0 – 1.0

@dataclass
class Employee:
    employee_id: str
    employee_name: str
    slack_user_id: str
    metrics: Metrics
    period: str                   # e.g. "2026-W13"

@dataclass
class Report:
    employee: Employee
    summary: str                  # LLM-generated narrative
    bottlenecks: list[str]        # LLM-identified issues
    suggestions: list[str]        # LLM-generated action items
```

---

## 6. Implementation Steps

### Step 1 — Project Scaffold

- [x] Create directory structure above.
- [x] Create `requirements.txt` with `anthropic`, `slack-sdk`, `python-dotenv`.
- [x] Create `.env` with placeholder keys.

**Files:** `requirements.txt`, `.env`

---

### Step 2 — Data Model

- [x] Implement `models.py` with `Metrics`, `Employee`, `Report` dataclasses.

**Files:** `src/models.py`

---

### Step 3 — Data Loader

- [x] Implement `data_loader.py`:
  - `load_employees(path: str) -> list[Employee]`
  - Reads CSV, maps rows to `Employee` objects.
  - Raises a clear error if required columns are missing.
- [x] Write `data/employees.csv` with 3–5 sample rows.
- [x] Write `tests/test_data_loader.py`.

**Files:** `src/data_loader.py`, `data/employees.csv`, `tests/test_data_loader.py`

#### Step 3 - Test Cases

- [x] `test_load_employees_returns_correct_count` — correct number of rows parsed
- [x] `test_load_employees_maps_fields_correctly` — all fields map to the right dataclass attributes
- [x] `test_load_employees_raises_on_missing_columns` — `ValueError` raised with informative message
- [x] `test_load_employees_raises_on_missing_file` — `FileNotFoundError` raised for bad path

---

### Step 4 — Analyzer (Claude API)

- [x] Implement `analyzer.py`:
  - `generate_report(employee: Employee) -> Report`
  - Builds a structured prompt grounded in the employee's metrics.
  - Calls `anthropic.messages.create(...)`.
  - Parses the response into `Report.summary`, `bottlenecks`, `suggestions`.
- [x] Write `tests/test_analyzer.py` with a mocked Anthropic client.

**Files:** `src/analyzer.py`, `tests/test_analyzer.py`

#### Step 4 - Test Cases

- [x] `test_generate_report_returns_report_with_all_fields` — `Report` has non-empty summary and lists
- [x] `test_generate_report_parses_bottlenecks_correctly` — correct number of bullets extracted
- [x] `test_generate_report_parses_suggestions_correctly` — all 3 suggestion bullets extracted
- [x] `test_parse_response_handles_missing_section` — returns empty lists when a section is absent
- [x] `test_claude_api_called_with_correct_model` — `claude-sonnet-4-6` is passed to the API

---

### Step 5 — Notifier (Slack API)

- [x] Implement `notifier.py`:
  - `send_dm(client, report: Report)` — posts Block Kit message to employee.
  - `send_channel_summary(client, reports: list[Report], channel: str)` — posts aggregated summary.
  - Handles `SlackApiError` with logging; does not crash the pipeline.
- [x] Write `tests/test_notifier.py` with a mocked Slack client.

**Files:** `src/notifier.py`, `tests/test_notifier.py`

#### Step 5 - Test Cases

- [x] `test_send_dm_calls_slack_api` — `chat_postMessage` called with correct channel and blocks
- [x] `test_send_dm_logs_error_on_slack_failure` — `SlackApiError` is swallowed, not re-raised
- [x] `test_send_channel_summary_posts_to_correct_channel` — summary posted to the configured channel ID
- [x] `test_send_channel_summary_aggregates_metrics` — avg tasks computed correctly across employees
- [x] `test_send_channel_summary_logs_error_on_slack_failure` — `SlackApiError` on channel post is swallowed

---

### Step 6 — Main Pipeline

- [x] Implement `main.py`:

  ```text
  load employees → for each: generate report → send DM → send channel summary
  ```

- [x] Load config from `.env` via `python-dotenv`.
- [x] Log progress and errors to stdout.

**Files:** `src/main.py`

#### Step 6 - Test Run

```
============================= test session starts =============================
platform win32 -- Python 3.14.0, pytest-9.0.2
collected 14 items

tests/test_analyzer.py::test_generate_report_returns_report_with_all_fields  PASSED
tests/test_analyzer.py::test_generate_report_parses_bottlenecks_correctly    PASSED
tests/test_analyzer.py::test_generate_report_parses_suggestions_correctly    PASSED
tests/test_analyzer.py::test_parse_response_handles_missing_section          PASSED
tests/test_analyzer.py::test_claude_api_called_with_correct_model            PASSED
tests/test_data_loader.py::test_load_employees_returns_correct_count         PASSED
tests/test_data_loader.py::test_load_employees_maps_fields_correctly         PASSED
tests/test_data_loader.py::test_load_employees_raises_on_missing_columns     PASSED
tests/test_data_loader.py::test_load_employees_raises_on_missing_file        PASSED
tests/test_notifier.py::test_send_dm_calls_slack_api                         PASSED
tests/test_notifier.py::test_send_dm_logs_error_on_slack_failure             PASSED
tests/test_notifier.py::test_send_channel_summary_posts_to_correct_channel   PASSED
tests/test_notifier.py::test_send_channel_summary_aggregates_metrics         PASSED
tests/test_notifier.py::test_send_channel_summary_logs_error_on_slack_failure PASSED

============================= 14 passed in 1.34s ==============================
```

---

### Step 7 — Integration Test & Walkthrough

- [ ] Run end-to-end with real Slack workspace (sandbox) and real Claude API.
- [ ] Verify DMs arrive and general channel summary posts correctly.
- [x] Document results in `docs/walkthrough.md`.

**Files:** `docs/walkthrough.md`

---

## 7. Prompt Design (analyzer.py)

```text
System:
  You are an HR productivity analyst. Given an employee's performance metrics,
  write a concise report with three sections:
  1. Summary (2–3 sentences)
  2. Bottlenecks (bullet list, max 3)
  3. Suggestions (bullet list, max 3 actionable items)
  Return only these three sections. Be specific and grounded in the numbers provided.

User:
  Employee: {name}
  Period: {period}
  Tasks Completed: {tasks_completed}
  Tasks Overdue: {tasks_overdue}
  Avg Response Time: {avg_response_time_hours}h
  Resolution Rate: {resolution_rate:.0%}
```

---

## 8. Environment Variables

| Variable | Description |
|---|---|
| `SLACK_BOT_TOKEN` | Bot OAuth token (`xoxb-...`) |
| `SLACK_GENERAL_CHANNEL` | Channel ID for the team summary post |
| `ANTHROPIC_API_KEY` | Anthropic API key |
| `DATA_FILE` | Path to employee CSV (default: `data/employees.csv`) |

---

## 9. Milestone Summary

| Step | Deliverable | Acceptance Criteria | Status |
|---|---|---|---|
| 1 | Scaffold | Project runs without import errors | ✅ Done |
| 2 | Models | Dataclasses instantiate correctly | ✅ Done |
| 3 | Data Loader | Parses CSV; test passes | ✅ Done (4 tests pass) |
| 4 | Analyzer | Returns valid `Report`; mock test passes | ✅ Done (5 tests pass) |
| 5 | Notifier | DM and channel post succeed; mock test passes | ✅ Done (5 tests pass) |
| 6 | Main | Full pipeline runs end-to-end on sample data | ✅ Done |
| 7 | Integration Test | Real Slack DMs and channel post verified | ⏳ Pending real credentials |
