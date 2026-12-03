from sqlalchemy import select, func
from sqlalchemy.orm import Session

from src.models.kpi import Kpi
from src.repositories.base import AbstractRepository


class SqlKpiRepository(AbstractRepository[Kpi]):
    """Репозиторий для работы с показателями KPI."""

    def __init__(self, session: Session):
        self.session = session

    def add(self, metric: Kpi) -> None:
        self.session.add(metric)

    def get(self, metric_id: int) -> Kpi | None:
        return self.session.get(Kpi, metric_id)

    def delete(self, metric_id: int) -> None:
        metric = self.get(metric_id)

        if metric is not None:
            self.session.delete(metric)

    def list_all(self) -> list[Kpi]:
        stmt = select(Kpi).order_by(Kpi.period, Kpi.metric_name)
        return list(self.session.scalars(stmt).all())

    def list_by_period(self, period: str) -> list[Kpi]:
        stmt = (
            select(Kpi)
            .where(Kpi.period == period)
            .order_by(Kpi.metric_name)
        )
        return list(self.session.scalars(stmt).all())

    def get_by_period_and_name(
        self, period: str, metric_name: str
    ) -> Kpi | None:
        stmt = select(Kpi).where(
            Kpi.period == period,
            Kpi.metric_name == metric_name
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def upsert(self, metric: Kpi) -> None:
        """Создание или обновление показателя KPI."""

        existing = self.get_by_period_and_name(
            metric.period,
            metric.metric_name
        )

        if existing is not None:
            existing.value = metric.value
            existing.calculated_at = func.now()
        else:
            self.session.add(metric)
