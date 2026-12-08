import asyncio
from decimal import Decimal
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.domain.exceptions import NotFoundError
from src.worker.local_tasks import (
    reserve_task,
    run_task_async,
    task_status,
)


def test_reserve_task():
    task_id = reserve_task()

    assert task_status(task_id)["status"] == "PENDING"


def test_unique_task_ids():
    assert reserve_task() != reserve_task()


@pytest.mark.asyncio
async def test_background_task_success():
    task_id = reserve_task()

    with patch(
        "src.worker.local_tasks.KpiService"
    ) as service:
        service.return_value.calculate_for_month.return_value = {
            "revenue": Decimal("100000.00"),
            "cost": Decimal("25000.00"),
            "profitability": Decimal("75.00"),
            "avg_check": Decimal("25.00"),
        }

        await run_task_async(task_id, "2026-01")

    status = task_status(task_id)

    assert status["status"] == "SUCCESS"
    assert status["result"]["revenue"] == "100000.00"
    assert status["result"]["profitability"] == "75.00"


@pytest.mark.asyncio
async def test_background_task_failure():
    task_id = reserve_task()

    with patch(
        "src.worker.local_tasks.KpiService"
    ) as service:
        service.return_value.calculate_for_month.side_effect = (
            RuntimeError("Database error")
        )

        await run_task_async(task_id, "2026-01")

    assert task_status(task_id)["status"] == "FAILURE"


@pytest.mark.asyncio
async def test_async_wrapper_uses_thread():
    with patch(
        "src.worker.local_tasks.asyncio.to_thread"
    ) as to_thread:
        await run_task_async("test-id", "2026-01")

        to_thread.assert_awaited_once()


def test_unknown_task():
    with pytest.raises(NotFoundError):
        task_status("unknown-task")


def test_recalculate_api():
    client = TestClient(app)

    with patch(
        "src.worker.local_tasks.KpiService"
    ) as service:
        service.return_value.calculate_for_month.return_value = {
            "revenue": Decimal("100000.00")
        }

        response = client.post("/kpi/recalculate/2026-01")

    assert response.status_code == 202

    task_id = response.json()["task_id"]
    status_response = client.get(f"/tasks/{task_id}")

    assert status_response.status_code == 200
    assert status_response.json()["status"] == "SUCCESS"


def test_invalid_month():
    client = TestClient(app)

    response = client.post("/kpi/recalculate/2026-13")

    assert response.status_code == 422


def test_unknown_task_api():
    client = TestClient(app)

    response = client.get("/tasks/unknown-task")

    assert response.status_code == 404

@pytest.mark.asyncio
async def test_retry_then_success():
    from sqlalchemy.exc import OperationalError

    task_id = reserve_task()

    with patch("src.worker.local_tasks.KpiService") as service:
        calculate = service.return_value.calculate_for_month

        calculate.side_effect = [
            OperationalError(None, None, Exception("Database unavailable")),
            OperationalError(None, None, Exception("Database unavailable")),
            {"revenue": Decimal("100.00")},
        ]

        await run_task_async(task_id, "2026-01")

        assert calculate.call_count == 3

    assert task_status(task_id)["status"] == "SUCCESS"


@pytest.mark.asyncio
async def test_retry_exhausted():
    from sqlalchemy.exc import OperationalError

    task_id = reserve_task()

    with patch("src.worker.local_tasks.KpiService") as service:
        calculate = service.return_value.calculate_for_month

        calculate.side_effect = OperationalError(
            None, None, Exception("Database unavailable")
        )

        await run_task_async(task_id, "2026-01")

        assert calculate.call_count == 3

    assert task_status(task_id)["status"] == "FAILURE"


@pytest.mark.asyncio
async def test_non_retryable_error():
    task_id = reserve_task()

    with patch("src.worker.local_tasks.KpiService") as service:
        calculate = service.return_value.calculate_for_month
        calculate.side_effect = ValueError("Invalid data")

        await run_task_async(task_id, "2026-01")

        assert calculate.call_count == 1

    assert task_status(task_id)["status"] == "FAILURE"

def test_background_b2_integration(tmp_path):
    from datetime import date
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import sessionmaker

    from src.database import Base
    from src.models import Kpi, Product, Sale, User
    from src.uow import UnitOfWork

    db_path = tmp_path / "test_background.db"

    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )

    try:
        Base.metadata.create_all(engine)
        sessions = sessionmaker(bind=engine)

        with sessions.begin() as session:
            session.add_all([
                Product(
                    id=1,
                    name="Тестовый товар",
                    category="Тест",
                    price=25,
                ),
                User(
                    id=1,
                    username="manager",
                    email="manager@example.test",
                    password_hash="test",
                    role="manager",
                ),
            ])

            session.flush()

            session.add(
                Sale(
                    sale_date=date(2026, 1, 5),
                    month="2026-01",
                    revenue=Decimal("100.00"),
                    cost=Decimal("25.00"),
                    orders_count=4,
                    product_id=1,
                    manager_id=1,
                )
            )

        client = TestClient(app)

        with patch(
            "src.worker.local_tasks.UnitOfWork",
            side_effect=lambda: UnitOfWork(
                session_factory=sessions
            ),
        ):
            response = client.post(
                "/kpi/recalculate/2026-01"
            )

        assert response.status_code == 202

        task_id = response.json()["task_id"]

        status = client.get(
            f"/tasks/{task_id}"
        ).json()

        assert status["status"] == "SUCCESS"

        with sessions() as session:
            metrics = session.scalars(
                select(Kpi).where(
                    Kpi.period == "2026-01"
                )
            ).all()

            assert len(metrics) == 4

            assert {
                metric.metric_name: metric.value
                for metric in metrics
            } == {
                "revenue": Decimal("100.00"),
                "cost": Decimal("25.00"),
                "profitability": Decimal("75.00"),
                "avg_check": Decimal("25.00"),
            }

    finally:
        engine.dispose()