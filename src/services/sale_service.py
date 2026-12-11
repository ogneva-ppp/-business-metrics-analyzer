from src.domain.exceptions import NotFoundError, ValidationError
from src.models.sale import Sale
from src.schemas.sale import SaleCreate, SaleRead, SaleUpdate
from src.uow import UnitOfWork


class SaleService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def _get_sale(self, sale_id: int) -> Sale:
        sale = self.uow.sales.get(sale_id)
        if sale is None:
            raise NotFoundError(f"Продажа {sale_id} не найдена")
        return sale

    def create(self, data: SaleCreate) -> SaleRead:
        with self.uow:
            if self.uow.products.get(data.product_id) is None:
                raise ValidationError("Товар не найден", field="product_id")

            manager = self.uow.users.get(data.manager_id)
            if manager is None or manager.role != "manager":
                raise ValidationError(
                    "Указанный пользователь должен быть менеджером",
                    field="manager_id",
                )

            sale = Sale(**data.model_dump())
            self.uow.sales.add(sale)
            self.uow.flush()
            return SaleRead.model_validate(sale)

    def get(self, sale_id: int) -> SaleRead:
        with self.uow:
            return SaleRead.model_validate(self._get_sale(sale_id))

    def list_by_month(self, month: str) -> list[SaleRead]:
        with self.uow:
            return [
                SaleRead.model_validate(sale)
                for sale in self.uow.sales.list_by_month(month)
            ]

    def update(self, sale_id: int, data: SaleUpdate) -> SaleRead:
        with self.uow:
            sale = self._get_sale(sale_id)
            for name, value in data.model_dump(exclude_unset=True).items():
                setattr(sale, name, value)
            return SaleRead.model_validate(sale)

    def delete(self, sale_id: int) -> None:
        with self.uow:
            self._get_sale(sale_id)
            self.uow.sales.delete(sale_id)
