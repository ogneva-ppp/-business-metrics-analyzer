from decimal import Decimal

import pytest
from sqlalchemy.exc import OperationalError
from tenacity import wait_none

from src.worker import local_tasks


@pytest.mark.parametrize(
    ("errors", "calls", "status"),
    [
        ([OperationalError("select", {}, RuntimeError("temporary"))], 2, "SUCCESS"),
        ([OperationalError("select", {}, RuntimeError("persistent"))] * 3, 3, "FAILURE"),
        ([ValueError("invalid month")], 1, "FAILURE"),
    ],
)
def test_background_retry(monkeypatch, errors, calls, status):
    attempts = []
    failures = iter(errors)

    def calculate(self, month):
        attempts.append(month)
        error = next(failures, None)
        if error is not None:
            raise error
        return {"revenue": Decimal("10.00")}

    monkeypatch.setattr(local_tasks.KpiService, "calculate_for_month", calculate)
    monkeypatch.setattr(
        local_tasks,
        "calculate_with_retry",
        local_tasks.calculate_with_retry.retry_with(wait=wait_none()),
    )

    task_id = local_tasks.reserve_task()
    local_tasks.run_task(task_id, "2026-01")
    result = local_tasks.task_status(task_id)

    assert result["status"] == status
    assert attempts == ["2026-01"] * calls
    if status == "SUCCESS":
        assert result["result"] == {"revenue": "10.00"}
