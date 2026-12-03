from decimal import Decimal

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from src.models.sale import Sale
from src.repositories.base import AbstractRepository


class SqlSaleRepository(AbstractRepository[Sale]):
    """Репозиторий для работы с продажами."""

    def __init__(self, session: Session):
        self.session = session

    def add(self, sale: Sale) -> None:
        self.session.add(sale)

    def get(self, sale_id: int) -> Sale | None:
        return self.session.get(Sale, sale_id)

    def delete(self, sale_id: int) -> None:
        sale = self.get(sale_id)

        if sale is not None:
            self.session.delete(sale)

    def list_by_month(self, month: str) -> list[Sale]:
        stmt = (
            select(Sale)
            .where(Sale.month == month)
            .order_by(Sale.sale_date)
        )
        return list(self.session.scalars(stmt).all())

    def list_by_manager(self, manager_id: int) -> list[Sale]:
        stmt = select(Sale).where(Sale.manager_id == manager_id)
        return list(self.session.scalars(stmt).all())

    def total_revenue(self, month: str) -> Decimal:
        stmt = select(func.sum(Sale.revenue)).where(
            Sale.month == month
        )
        return self.session.execute(stmt).scalar() or Decimal("0.00")

    def total_cost(self, month: str) -> Decimal:
        stmt = select(func.sum(Sale.cost)).where(
            Sale.month == month
        )
        return self.session.execute(stmt).scalar() or Decimal("0.00")

    def total_orders(self, month: str) -> int:
        stmt = select(func.sum(Sale.orders_count)).where(
            Sale.month == month
        )
        return self.session.execute(stmt).scalar() or 0
