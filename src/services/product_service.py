from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from src.domain.exceptions import ConflictError, NotFoundError
from src.models.product import Product
from src.uow import UnitOfWork


class ProductData(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=50)
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    description: str | None = Field(default=None, max_length=255)


class ProductRead(ProductData):
    model_config = ConfigDict(from_attributes=True)

    id: int


class ProductService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def _get_product(self, product_id: int) -> Product:
        product = self.uow.products.get(product_id)
        if product is None:
            raise NotFoundError(f"Товар {product_id} не найден")
        return product

    def create(self, data: ProductData) -> ProductRead:
        with self.uow:
            product = Product(**data.model_dump())
            self.uow.products.add(product)
            self.uow.flush()
            return ProductRead.model_validate(product)

    def get(self, product_id: int) -> ProductRead:
        with self.uow:
            return ProductRead.model_validate(self._get_product(product_id))

    def list_all(self) -> list[ProductRead]:
        with self.uow:
            return [
                ProductRead.model_validate(product)
                for product in self.uow.products.list_all()
            ]

    def update(self, product_id: int, data: ProductData) -> ProductRead:
        with self.uow:
            product = self._get_product(product_id)
            for name, value in data.model_dump().items():
                setattr(product, name, value)
            return ProductRead.model_validate(product)

    def delete(self, product_id: int) -> None:
        with self.uow:
            product = self._get_product(product_id)
            if product.sales:
                raise ConflictError("Нельзя удалить товар, у которого есть продажи")
            self.uow.products.delete(product_id)
