from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from src.api.main import app
from src.worker.celery_app import celery_app, recalculate_kpi


METRICS = {
    "revenue": Decimal("1000.00"),
    "cost": Decimal("600.00"),
    "profitability": Decimal("40.00"),
    "avg_check": Decimal("250.00"),
}

EXPECTED_RESULT = {
    name: str(value)
    for name, value in METRICS.items()
}


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


def test_task_submission(client):
    """Проверка запуска задачи через delay."""

    with patch.object(recalculate_kpi, "delay") as delay:
        delay.return_value.id = "test-task-a1"

        response = client.post(
            "/kpi/recalculate/2026-01"
        )

        assert response.status_code == 202
        assert response.json() == {
            "task_id": "test-task-a1"
        }

        delay.assert_called_once_with("2026-01")


def test_invalid_month(client):
    """Проверка валидации расчётного периода."""

    with patch.object(recalculate_kpi, "delay") as delay:
        response = client.post(
            "/kpi/recalculate/2026-13"
        )

        assert response.status_code == 422
        delay.assert_not_called()


def test_task_status(client):
    """Проверка промежуточных статусов и ошибки."""

    with patch.object(celery_app, "AsyncResult") as result:
        for state in ("PENDING", "STARTED", "RETRY"):
            result.return_value = SimpleNamespace(
                state=state
            )

            response = client.get("/tasks/test-task-a1")

            assert response.status_code == 200
            assert response.json() == {"status": state}

        result.return_value = SimpleNamespace(
            state="FAILURE"
        )

        response = client.get("/tasks/test-task-a1")

        assert response.status_code == 200
        assert response.json()["status"] == "FAILURE"
        assert "error" in response.json()


def test_successful_task_status(client):
    """Проверка получения результата задачи."""

    with patch.object(celery_app, "AsyncResult") as result:
        result.return_value = SimpleNamespace(
            state="SUCCESS",
            result={
                "result": EXPECTED_RESULT,
                "finished_ns": 1000000,
            },
        )

        response = client.get("/tasks/test-task-a1")

        assert response.status_code == 200
        assert response.json()["status"] == "SUCCESS"
        assert response.json()["result"] == EXPECTED_RESULT


def test_background_calculation():
    """Проверка результата фонового пересчёта."""

    with patch(
        "src.worker.celery_app.KpiService"
    ) as service:
        calculate = service.return_value.calculate_for_month
        calculate.return_value = METRICS

        result = recalculate_kpi.apply(
            args=["2026-01"]
        )

        assert result.successful()
        assert result.result["result"] == EXPECTED_RESULT
        assert isinstance(result.result["finished_ns"], int)

        calculate.assert_called_once_with("2026-01")


def test_retry_then_success():
    """Повторный запуск после временной ошибки БД."""

    error = OperationalError(
        "SELECT",
        {},
        Exception("Temporary database error"),
    )

    with patch(
        "src.worker.celery_app.KpiService"
    ) as service:
        calculate = service.return_value.calculate_for_month
        calculate.side_effect = [error, METRICS]

        result = recalculate_kpi.apply(
            args=["2026-01"]
        )

        assert result.successful()
        assert calculate.call_count == 2
        assert result.result["result"] == EXPECTED_RESULT


def test_retry_limit():
    """Проверка ограничения повторных попыток."""

    error = OperationalError(
        "SELECT",
        {},
        Exception("Database unavailable"),
    )

    with patch(
        "src.worker.celery_app.KpiService"
    ) as service:
        calculate = service.return_value.calculate_for_month
        calculate.side_effect = error

        result = recalculate_kpi.apply(
            args=["2026-01"],
            throw=False,
        )

        assert result.failed()

        # Первый запуск и три повторные попытки.
        assert calculate.call_count == 4
        assert isinstance(result.result, OperationalError)
