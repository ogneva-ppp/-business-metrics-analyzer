from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SaleCreate(BaseModel):
    """Схема создания продажи."""

    sale_date: date
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    revenue: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    cost: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    orders_count: int = Field(ge=1)
    manager_id: int = Field(gt=0)
    product_id: int = Field(gt=0)

    @field_validator("month")
    @classmethod
    def month_matches_date(cls, v: str, info):
        sale_date = info.data.get("sale_date")

        if sale_date and v != sale_date.strftime("%Y-%m"):
            raise ValueError("month должен соответствовать sale_date")

        return v


class SaleUpdate(BaseModel):
    """Схема обновления продажи."""

    revenue: Decimal | None = Field(
        default=None, gt=0, max_digits=12, decimal_places=2
    )
    cost: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )
    orders_count: int | None = Field(default=None, ge=1)

    @field_validator("revenue", "cost", "orders_count")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Значение поля не может быть null")
        return value


class SaleRead(BaseModel):
    """Схема получения информации о продаже."""

    id: int
    sale_date: date
    month: str
    revenue: Decimal
    cost: Decimal
    orders_count: int
    manager_id: int
    product_id: int

    model_config = ConfigDict(from_attributes=True)
