from enum import Enum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Segment(str, Enum):
    STANDARD = "Standard"
    VIP = "VIP"
    CORPORATE = "Corporate"


class CustomerData(BaseModel):
    """Данные клиента, передаваемые при создании и полном обновлении."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: Annotated[str, Field(min_length=2, max_length=100, examples=["Иван Петров"])]
    email: EmailStr = Field(examples=["ivan@example.com"])
    phone: Annotated[
        str, Field(pattern=r"^\+?[0-9]{7,15}$", examples=["+79001234567"])
    ]
    segment: Segment = Field(examples=["VIP"])


class Customer(CustomerData):
    """Клиент с идентификатором, присвоенным сервером."""

    id: int = Field(gt=0, examples=[1])


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, examples=["admin"])
    password: str = Field(min_length=1, examples=["secret"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 1800


class ErrorResponse(BaseModel):
    detail: str
