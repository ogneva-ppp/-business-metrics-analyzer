from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import Base
from src.models.sale import Sale
from src.models.product import Product
from src.models.user import User
import src.models
from src.uow import UnitOfWork


@pytest.fixture
def uow():
    """Создание изолированной тестовой базы данных."""

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    unit = UnitOfWork(session_factory=session_factory)

    with unit:
        manager = User(
            username="test_manager",
            email="manager@example.com",
            password_hash="test_hash",
            role="manager",
        )

        product = Product(
            name="Test product",
            category="Test category",
            price=Decimal("1000.00"),
        )

        unit.users.add(manager)
        unit.products.add(product)
        unit.flush()

    yield unit

    Base.metadata.drop_all(engine)
    engine.dispose()


def create_test_sale():
    return Sale(
        sale_date=date(2026, 1, 15),
        month="2026-01",
        revenue=Decimal("10000.00"),
        cost=Decimal("6000.00"),
        orders_count=5,
        manager_id=1,
        product_id=1,
    )


def test_uow_commit(uow):
    """Проверка сохранения успешной транзакции."""

    with uow:
        uow.sales.add(create_test_sale())

    with uow:
        sales = uow.sales.list_by_month("2026-01")

        assert len(sales) == 1
        assert sales[0].revenue == Decimal("10000.00")


def test_uow_rollback(uow):
    """Проверка отката транзакции при исключении."""

    with pytest.raises(RuntimeError, match="Transaction failed"):
        with uow:
            uow.sales.add(create_test_sale())
            uow.flush()

            assert len(
                uow.sales.list_by_month("2026-01")
            ) == 1

            raise RuntimeError("Transaction failed")

    with uow:
        assert uow.sales.list_by_month("2026-01") == []


def test_uow_session_closed(uow):
    """Проверка закрытия сессии после транзакции."""

    with uow:
        assert uow.session is not None

    assert uow.session is None


def test_uow_shared_session(uow):
    """Проверка использования общей сессии."""

    with uow:
        assert uow.sales.session is uow.session
        assert uow.products.session is uow.session
        assert uow.kpi.session is uow.session
        assert uow.users.session is uow.session
