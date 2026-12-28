from threading import RLock
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.auth import auth_required
from app.models import Customer, CustomerData, ErrorResponse, Segment


router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Клиенты"],
    dependencies=[Depends(auth_required)],
    responses={401: {"model": ErrorResponse, "description": "Требуется действующий JWT"}},
)
customers_db: dict[int, Customer] = {}
next_id = 1
db_lock = RLock()

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Клиент не найден"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Email уже используется"}}


def get_existing(customer_id: int) -> Customer:
    customer = customers_db.get(customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    return customer


def ensure_unique_email(email: str, exclude_id: int | None = None) -> None:
    if any(
        c.email.casefold() == email.casefold() and c.id != exclude_id
        for c in customers_db.values()
    ):
        raise HTTPException(status_code=409, detail="Клиент с таким email уже существует")


@router.get(
    "",
    response_model=list[Customer],
    summary="Получить список клиентов",
    description="Список отсортирован по ID; поддерживаются пагинация и фильтрация по сегменту.",
)
def list_customers(
    skip: Annotated[int, Query(ge=0, description="Сколько записей пропустить")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Максимум записей")] = 10,
    segment: Annotated[Segment | None, Query(description="Фильтр по сегменту")] = None,
) -> list[Customer]:
    with db_lock:
        customers = sorted(customers_db.values(), key=lambda c: c.id)
        if segment is not None:
            customers = [c for c in customers if c.segment == segment]
        return customers[skip:skip + limit]


@router.get(
    "/{customer_id}",
    response_model=Customer,
    summary="Получить клиента по ID",
    description="Возвращает карточку клиента с указанным идентификатором.",
    responses=NOT_FOUND,
)
def read_customer(customer_id: int) -> Customer:
    with db_lock:
        return get_existing(customer_id)


@router.post(
    "",
    response_model=Customer,
    status_code=status.HTTP_201_CREATED,
    summary="Создать клиента",
    description="Проверяет поля, уникальность email и присваивает новый идентификатор.",
    responses=CONFLICT,
)
def create_customer(data: CustomerData, response: Response) -> Customer:
    global next_id
    with db_lock:
        ensure_unique_email(data.email)
        customer = Customer(id=next_id, **data.model_dump())
        customers_db[next_id] = customer
        next_id += 1
        response.headers["Location"] = f"/api/v1/customers/{customer.id}"
        return customer


@router.put(
    "/{customer_id}",
    response_model=Customer,
    summary="Полностью обновить клиента",
    description="Заменяет все изменяемые поля, сохраняя идентификатор.",
    responses={**NOT_FOUND, **CONFLICT},
)
def update_customer(customer_id: int, data: CustomerData) -> Customer:
    with db_lock:
        get_existing(customer_id)
        ensure_unique_email(data.email, exclude_id=customer_id)
        customer = Customer(id=customer_id, **data.model_dump())
        customers_db[customer_id] = customer
        return customer


@router.delete(
    "/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Удалить клиента",
    description="Удаляет карточку клиента. Успешный ответ не содержит тела.",
    responses=NOT_FOUND,
)
def delete_customer(customer_id: int) -> Response:
    with db_lock:
        get_existing(customer_id)
        del customers_db[customer_id]
        return Response(status_code=status.HTTP_204_NO_CONTENT)
