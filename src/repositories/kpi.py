from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert

from src.models.kpi import Kpi
from src.models.metric_setting import MetricSetting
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
            Kpi.metric_name == metric_name,
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def ensure_settings(self, formulas: dict[str, str]) -> None:
        """Создаёт недостающие настройки показателей."""
        dialect = self.session.get_bind().dialect.name

        if dialect == "sqlite":
            insert = sqlite_insert
        elif dialect == "postgresql":
            insert = pg_insert
        else:
            raise NotImplementedError(f"Неподдерживаемая СУБД: {dialect}")

        rows = [
            {"metric_name": name, "formula": formula, "is_active": True}
            for name, formula in formulas.items()
        ]
        stmt = insert(MetricSetting).values(rows)
        self.session.execute(
            stmt.on_conflict_do_nothing(index_elements=["metric_name"])
        )

    def upsert(self, metric: Kpi) -> None:
        """Атомарное создание или обновление KPI."""
        dialect = self.session.get_bind().dialect.name

        values = {
            "period": metric.period,
            "metric_name": metric.metric_name,
            "value": metric.value,
        }

        if dialect == "sqlite":
            stmt = sqlite_insert(Kpi).values(**values)
        elif dialect == "postgresql":
            stmt = pg_insert(Kpi).values(**values)
        else:
            raise NotImplementedError(f"Неподдерживаемая СУБД: {dialect}")

        stmt = stmt.on_conflict_do_update(
            index_elements=["period", "metric_name"],
            set_={
                "value": stmt.excluded.value,
                "calculated_at": func.now(),
            },
        )

        self.session.execute(stmt)
        self.session.expire_all()
