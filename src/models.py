from dataclasses import dataclass


@dataclass
class Metrics:
    tasks_completed: int
    tasks_overdue: int
    avg_response_time_hours: float
    resolution_rate: float  # 0.0 – 1.0


@dataclass
class Employee:
    employee_id: str
    employee_name: str
    slack_user_id: str
    metrics: Metrics
    period: str  # e.g. "2026-W13"


@dataclass
class Report:
    employee: Employee
    summary: str          # LLM-generated narrative
    bottlenecks: list     # LLM-identified issues
    suggestions: list     # LLM-generated action items
