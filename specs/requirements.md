# Requirements Document

## 1. Overview

A Slack bot for the HR department of an OTA (Online Travel Agency) that automatically analyzes employee performance and bottlenecks, then delivers personalized productivity insights via Slack.

---

## 2. Stakeholders

| Role | Description |
|---|---|
| HR Staff | Configures and triggers performance reports |
| Employees | Receive DM notifications with their own performance data |
| Team Leads | View summary reports in the general channel |

---

## 3. Functional Requirements

### FR-01: Performance Analysis

- The system should analyze each employee's performance metrics from a data source (e.g., ticketing system, HR database, or CSV).
- The system should identify bottlenecks (e.g., tasks overdue, response time, resolution rate).
- The system should generate productivity improvement suggestions based on the analysis.

### FR-02: Slack DM Notification

- The system should send a personalized DM to each employee containing:
  - Their performance summary (KPIs, scores, trends)
  - Identified bottlenecks with context
  - Actionable suggestions for improvement
- Messages should be formatted using Slack Block Kit for readability.

### FR-03: General Channel Summary

- The system should post an anonymized or aggregated team-level summary to a designated general channel.
- The summary should include team-wide metrics and notable trends.

### FR-04: LLM-Powered Suggestions

- The system should use an LLM (e.g., Claude API) to generate natural-language performance summaries and suggestions.
- Prompts should be grounded in the employee's actual metrics to avoid hallucination.

---

## 4. Non-Functional Requirements

### NFR-01: Simplicity

- The codebase should be minimal and readable, prioritizing maintainability over premature abstraction.

### NFR-02: Reliability

- The bot should handle API rate limits gracefully (retry with backoff).
- Failed DM deliveries should be logged for HR review.

---

## 5. Data Requirements

| Field | Type | Description |
|---|---|---|
| `employee_id` | string | Unique identifier for the employee |
| `employee_name` | string | Display name for Slack messaging |
| `slack_user_id` | string | Slack user ID for DM targeting |
| `metrics` | object | KPIs: tasks completed, response time, overdue count, etc. |
| `period` | string | Reporting period (e.g., `2026-W13`) |

---

## 6. System Constraints

- Platform: Slack (Bolt SDK or Slack Web API)
- Language: Python
- LLM: Claude API (claude-sonnet-4-6 or later)
- Deployment: Local script

---

## 7. Acceptance Criteria

| ID | Criterion |
|---|---|
| AC-01 | Given valid employee metrics, the bot sends a DM to each employee with a performance summary and suggestions. |
| AC-02 | Given a completed run, an aggregated summary is posted to the general channel. |
| AC-03 | Given invalid or missing employee data, the bot logs an error and shows the error message to the employee without crashing. |

---
