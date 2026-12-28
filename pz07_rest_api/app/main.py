from fastapi import FastAPI

from app.auth import router as auth_router
from app.routes import router as customers_router


app = FastAPI(
    title="Business Metrics Analyzer — Customer API",
    description=(
        "Практическое занятие № 7. REST API для учёта контрагентов: "
        "CRUD-операции с JWT-аутентификацией, пагинацией и фильтрацией."
    ),
    version="1.0.0",
    openapi_tags=[
        {"name": "Аутентификация", "description": "Получение JWT на 30 минут."},
        {"name": "Клиенты", "description": "Учёт и управление карточками клиентов."},
    ],
)
app.include_router(auth_router)
app.include_router(customers_router)
