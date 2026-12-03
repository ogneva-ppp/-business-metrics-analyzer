from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import src.models
from src.database import Base
from src.models.sale import Sale
from src.models.product import Product
from src.models.user import User
from src.models.kpi import Kpi
from src.models.metric_setting import MetricSetting
from src.uow import UnitOfWork


@pytest.fixture
def session_factory(tmp_path):
    """Изолированная база данных для тестирования."""

    db_path = tmp_path / "test_repositories.db"

    engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={
            "check_same_thread": False,
            "timeout": 30,
        },
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    with UnitOfWork(factory) as uow:
        uow.users.add(
            User(
                username="test_manager",
                email="manager@example.com",
                password_hash="test_hash",
                role="manager",
            )
        )

        uow.products.add(
            Product(
                name="Test product",
                category="Test category",
                price=Decimal("1000.00"),
            )
        )

        uow.session.add(
            MetricSetting(
                metric_name="revenue",
                formula="SUM(revenue)",
                is_active=True,
            )
        )

    yield factory

    engine.dispose()


def make_sale():
    return Sale(
        sale_date=date(2026, 1, 15),
        month="2026-01",
        revenue=Decimal("10000.00"),
        cost=Decimal("6000.00"),
        orders_count=5,
        manager_id=1,
        product_id=1,
    )


def test_sale_repository_crud(session_factory):
    with UnitOfWork(session_factory) as uow:
        sale = make_sale()
        uow.sales.add(sale)
        uow.flush()
        sale_id = sale.id

    with UnitOfWork(session_factory) as uow:
        sale = uow.sales.get(sale_id)

        assert sale is not None
        assert sale.revenue == Decimal("10000.00")

        sale.revenue = Decimal("12000.00")

    with UnitOfWork(session_factory) as uow:
        assert uow.sales.get(sale_id).revenue == Decimal("12000.00")
        uow.sales.delete(sale_id)

    with UnitOfWork(session_factory) as uow:
        assert uow.sales.get(sale_id) is None


def test_sale_totals(session_factory):
    with UnitOfWork(session_factory) as uow:
        uow.sales.add(make_sale())
        uow.sales.add(make_sale())
        uow.flush()

        assert uow.sales.total_revenue(
            "2026-01"
        ) == Decimal("20000.00")

        assert uow.sales.total_cost(
            "2026-01"
        ) == Decimal("12000.00")

        assert uow.sales.total_orders("2026-01") == 10


def test_empty_month(session_factory):
    with UnitOfWork(session_factory) as uow:
        assert uow.sales.total_revenue("2026-12") == 0
        assert uow.sales.total_cost("2026-12") == 0
        assert uow.sales.total_orders("2026-12") == 0


def test_product_repository(session_factory):
    with UnitOfWork(session_factory) as uow:
        assert uow.products.get(1) is not None
        assert len(uow.products.list_all()) == 1

        products = uow.products.list_by_category(
            "Test category"
        )

        assert len(products) == 1
        assert products[0].name == "Test product"


def test_manager_sales(session_factory):
    with UnitOfWork(session_factory) as uow:
        assert not uow.users.has_sales(1)

        uow.sales.add(make_sale())
        uow.flush()

        assert uow.users.has_sales(1)
        assert len(uow.sales.list_by_manager(1)) == 1


def test_user_repository(session_factory):
    with UnitOfWork(session_factory) as uow:
        user = uow.users.get_by_username("test_manager")

        assert user is not None
        assert user.role == "manager"

        assert uow.users.get_by_email(
            "manager@example.com"
        ).id == user.id

        assert len(uow.users.list_by_role("manager")) == 1


def test_kpi_upsert_idempotent(session_factory):
    with UnitOfWork(session_factory) as uow:
        uow.kpi.upsert(
            Kpi(
                period="2026-01",
                metric_name="revenue",
                value=Decimal("10000.00"),
            )
        )

    with UnitOfWork(session_factory) as uow:
        uow.kpi.upsert(
            Kpi(
                period="2026-01",
                metric_name="revenue",
                value=Decimal("15000.00"),
            )
        )

    with UnitOfWork(session_factory) as uow:
        metrics = uow.kpi.list_by_period("2026-01")

        assert len(metrics) == 1
        assert metrics[0].value == Decimal("15000.00")


def test_kpi_concurrent_upsert(session_factory):
    """Проверка конкурентной записи KPI."""

    barrier = Barrier(4, timeout=30)

    def save_metric(value):
        with UnitOfWork(session_factory) as uow:
            barrier.wait()

            uow.kpi.upsert(
                Kpi(
                    period="2026-01",
                    metric_name="revenue",
                    value=Decimal(value),
                )
            )

    values = ["10000", "20000", "30000", "40000"]

    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(save_metric, values))

    with UnitOfWork(session_factory) as uow:
        metrics = uow.kpi.list_by_period("2026-01")

        assert len(metrics) == 1

        assert metrics[0].value in {
            Decimal(value) for value in values
        }
