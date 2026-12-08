from decimal import Decimal
from unittest.mock import patch, MagicMock

from sqlalchemy.exc import OperationalError

from src.services.task_dispatcher import KpiTaskDispatcher
from src.worker.celery_app import celery_app, run_kpi_job, TASK_NAME


METRICS = {
    "revenue": Decimal("1000.00"),
    "cost": Decimal("600.00"),
    "profitability": Decimal("40.00"),
    "avg_check": Decimal("250.00"),
}


def test_task_dispatcher():
    """Проверка постановки задачи через apply_async."""
    with patch.object(celery_app, "signature") as signature:
        task = MagicMock()
        task.id = "test-task-id"

        signature.return_value.apply_async.return_value = task

        result = KpiTaskDispatcher().submit("2026-01")

        assert result == "test-task-id"

        signature.assert_called_once_with(
            TASK_NAME,
            kwargs={"month": "2026-01"},
            immutable=True,
        )

        signature.return_value.apply_async.assert_called_once_with(
            queue=celery_app.conf.task_default_queue
        )


def test_background_kpi_calculation():
    """Проверка корректности результата фоновой задачи."""
    with patch(
        "src.worker.celery_app.KpiService"
    ) as service:
        service.return_value.calculate_for_month.return_value = METRICS

        result = run_kpi_job.apply(args=["2026-01"])

        assert result.successful()

        assert result.result["result"] == {
            name: str(value)
            for name, value in METRICS.items()
        }

        assert isinstance(result.result["finished_ns"], int)

        service.return_value.calculate_for_month.assert_called_once_with(
            "2026-01"
        )


def test_retry_then_success():
    """Проверка повторного запуска после временной ошибки БД."""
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

        result = run_kpi_job.apply(args=["2026-01"])

        assert result.successful()
        assert calculate.call_count == 2

        assert result.result["result"] == {
            name: str(value)
            for name, value in METRICS.items()
        }


def test_retry_limit():
    """Проверка ограничения количества повторных попыток."""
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

        result = run_kpi_job.apply(
            args=["2026-01"],
            throw=False,
        )

        assert result.failed()

        # Первоначальный запуск и три повторные попытки.
        assert calculate.call_count == 4
        assert isinstance(result.result, OperationalError)