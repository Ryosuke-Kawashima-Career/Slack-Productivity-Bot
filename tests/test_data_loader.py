import os
import tempfile
import pytest
from src.data_loader import load_employees

VALID_CSV = """\
employee_id,employee_name,slack_user_id,tasks_completed,tasks_overdue,avg_response_time_hours,resolution_rate,period
E001,Alice Johnson,U0123456789,42,3,1.5,0.93,2026-W13
E002,Bob Smith,U0234567890,28,8,4.2,0.78,2026-W13
"""

MISSING_COLUMN_CSV = """\
employee_id,employee_name,slack_user_id,tasks_completed
E001,Alice Johnson,U0123456789,42
"""


def _write_csv(content: str) -> str:
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8")
    f.write(content)
    f.close()
    return f.name


def test_load_employees_returns_correct_count():
    path = _write_csv(VALID_CSV)
    try:
        employees = load_employees(path)
        assert len(employees) == 2
    finally:
        os.unlink(path)


def test_load_employees_maps_fields_correctly():
    path = _write_csv(VALID_CSV)
    try:
        employees = load_employees(path)
        alice = employees[0]
        assert alice.employee_id == "E001"
        assert alice.employee_name == "Alice Johnson"
        assert alice.slack_user_id == "U0123456789"
        assert alice.metrics.tasks_completed == 42
        assert alice.metrics.tasks_overdue == 3
        assert alice.metrics.avg_response_time_hours == 1.5
        assert alice.metrics.resolution_rate == 0.93
        assert alice.period == "2026-W13"
    finally:
        os.unlink(path)


def test_load_employees_raises_on_missing_columns():
    path = _write_csv(MISSING_COLUMN_CSV)
    try:
        with pytest.raises(ValueError, match="missing required columns"):
            load_employees(path)
    finally:
        os.unlink(path)


def test_load_employees_raises_on_missing_file():
    with pytest.raises(FileNotFoundError):
        load_employees("nonexistent.csv")
