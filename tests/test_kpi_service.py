from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from src.database import Base
from src.models import Kpi, MetricSetting, Product, Sale, User
from src.services.kpi_service import KpiService
from src.uow import UnitOfWork


def test_monthly_kpi_calculation_and_recalculation():
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    try:
        Base.metadata.create_all(engine)
        sessions = sessionmaker(bind=engine)

        with sessions.begin() as session:
            session.add_all([
                Product(id=1, name="Тестовый товар", category="Тест", price=25),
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

        service = KpiService(UnitOfWork(session_factory=sessions))
        expected = {
            "revenue": Decimal("100.00"),
            "cost": Decimal("25.00"),
            "profitability": Decimal("75.00"),
            "avg_check": Decimal("25.00"),
        }

        assert service.calculate_for_month("2026-01") == expected

        with sessions.begin() as session:
            sale = session.scalars(select(Sale)).one()
            sale.cost = Decimal("40.00")

        expected["cost"] = Decimal("40.00")
        expected["profitability"] = Decimal("60.00")
        assert service.calculate_for_month("2026-01") == expected

        with sessions() as session:
            metrics = session.scalars(
                select(Kpi).where(Kpi.period == "2026-01")
            ).all()
            assert len(metrics) == 4
            assert {metric.metric_name: metric.value for metric in metrics} == expected
            assert set(session.scalars(select(MetricSetting.metric_name))) == set(expected)

        assert service.calculate_for_month("2026-02") == {
            name: Decimal("0.00") for name in expected
        }
    finally:
        engine.dispose()
