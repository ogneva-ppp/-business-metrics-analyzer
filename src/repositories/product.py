from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.product import Product
from src.repositories.base import AbstractRepository


class SqlProductRepository(AbstractRepository[Product]):
    """Репозиторий для работы с товарами."""

    def __init__(self, session: Session):
        self.session = session

    def add(self, product: Product) -> None:
        self.session.add(product)

    def get(self, product_id: int) -> Product | None:
        return self.session.get(Product, product_id)

    def delete(self, product_id: int) -> None:
        product = self.get(product_id)

        if product is not None:
            self.session.delete(product)

    def list_all(self) -> list[Product]:
        stmt = select(Product).order_by(Product.id)
        return list(self.session.scalars(stmt).all())

    def list_by_category(self, category: str) -> list[Product]:
        stmt = (
            select(Product)
            .where(Product.category == category)
            .order_by(Product.id)
        )
        return list(self.session.scalars(stmt).all())
