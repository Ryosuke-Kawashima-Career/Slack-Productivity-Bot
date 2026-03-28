import csv
from src.models import Employee, Metrics

REQUIRED_COLUMNS = {
    "employee_id", "employee_name", "slack_user_id",
    "tasks_completed", "tasks_overdue",
    "avg_response_time_hours", "resolution_rate", "period",
}


def load_employees(path: str) -> list:
    """Load employees from a CSV file and return a list of Employee objects."""
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV is missing required columns: {missing}")

        employees = []
        for row in reader:
            metrics = Metrics(
                tasks_completed=int(row["tasks_completed"]),
                tasks_overdue=int(row["tasks_overdue"]),
                avg_response_time_hours=float(row["avg_response_time_hours"]),
                resolution_rate=float(row["resolution_rate"]),
            )
            employees.append(Employee(
                employee_id=row["employee_id"],
                employee_name=row["employee_name"],
                slack_user_id=row["slack_user_id"],
                metrics=metrics,
                period=row["period"],
            ))
        return employees
