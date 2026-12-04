from decimal import Decimal
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Path as ApiPath, Query, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from markdown import markdown

from src.domain.exceptions import ConflictError, NotFoundError, ValidationError
from src.schemas.sale import SaleCreate, SaleRead, SaleUpdate
from src.services.manager_service import ManagerService
from src.services.product_service import ProductData, ProductRead, ProductService
from src.services.sale_service import SaleService
from src.uow import UnitOfWork


app = FastAPI(title="Business Metrics Analyzer")

ANSWERS_FILE = Path(__file__).resolve().parents[2] / "docs" / "control_questions.md"
MONTH_PATTERN = r"^[0-9]{4}-(0[1-9]|1[0-2])$"

MENU = """
<nav>
    <a href="/">Главная</a> ·
    <a href="/docs">API</a> ·
    <a href="/answers">Ответы на вопросы</a>
</nav>
"""


def render_page(title: str, content: str) -> str:
    return f"""<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{title}</title>
</head>
<body style="max-width: 860px; margin: 32px auto; padding: 0 16px;
             font-family: system-ui, sans-serif; line-height: 1.6;">
    {MENU}
    <main>{content}</main>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home():
    return render_page("Главная", "<h1>Business Metrics Analyzer</h1>")


@app.get("/answers", response_class=HTMLResponse, include_in_schema=False)
def answers():
    source = ANSWERS_FILE.read_text(encoding="utf-8")
    content = markdown(source, extensions=["tables"])
    return render_page("Ответы на вопросы", content)


@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, error: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(ValidationError)
async def validation_handler(request: Request, error: ValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": str(error), "field": error.field},
    )


@app.exception_handler(ConflictError)
async def conflict_handler(request: Request, error: ConflictError):
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.post("/sales", response_model=SaleRead, status_code=201)
def create_sale(data: SaleCreate):
    return SaleService(UnitOfWork()).create(data)


@app.get("/sales", response_model=list[SaleRead])
def list_sales(month: Annotated[str, Query(pattern=MONTH_PATTERN)]):
    return SaleService(UnitOfWork()).list_by_month(month)


@app.get("/sales/{sale_id}", response_model=SaleRead)
def get_sale(sale_id: int):
    return SaleService(UnitOfWork()).get(sale_id)


@app.put("/sales/{sale_id}", response_model=SaleRead)
def update_sale(sale_id: int, data: SaleUpdate):
    return SaleService(UnitOfWork()).update(sale_id, data)


@app.delete("/sales/{sale_id}", status_code=204)
def delete_sale(sale_id: int):
    SaleService(UnitOfWork()).delete(sale_id)
    return Response(status_code=204)


@app.delete("/managers/{manager_id}", status_code=204)
def delete_manager(manager_id: int):
    ManagerService(UnitOfWork()).delete(manager_id)
    return Response(status_code=204)


@app.post("/products", response_model=ProductRead, status_code=201)
def create_product(data: ProductData):
    return ProductService(UnitOfWork()).create(data)


@app.get("/products", response_model=list[ProductRead])
def list_products():
    return ProductService(UnitOfWork()).list_all()


@app.get("/products/{product_id}", response_model=ProductRead)
def get_product(product_id: int):
    return ProductService(UnitOfWork()).get(product_id)


@app.put("/products/{product_id}", response_model=ProductRead)
def update_product(product_id: int, data: ProductData):
    return ProductService(UnitOfWork()).update(product_id, data)


@app.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int):
    ProductService(UnitOfWork()).delete(product_id)
    return Response(status_code=204)


@app.get("/kpi/{month}", response_model=dict[str, Decimal])
def get_monthly_kpi(month: Annotated[str, ApiPath(pattern=MONTH_PATTERN)]):
    with UnitOfWork() as uow:
        return {
            metric.metric_name: metric.value
            for metric in uow.kpi.list_by_period(month)
        }
@app.post("/kpi/recalculate/{month}", status_code=202)
def recalculate_kpi_a2(month: Annotated[str, ApiPath(pattern=MONTH_PATTERN)]):
    from kombu.exceptions import OperationalError
    from redis.exceptions import RedisError

    from src.services.task_dispatcher import KpiTaskDispatcher

    try:
        task_id = KpiTaskDispatcher().submit(month)
    except (OperationalError, RedisError):
        return JSONResponse(
            status_code=503,
            content={"detail": "Очередь задач недоступна"},
        )

    return {"task_id": task_id}


@app.get("/tasks/{task_id}")
def get_kpi_task_status(task_id: str):
    from redis.exceptions import RedisError

    from src.worker.celery_app import celery_app

    try:
        task = celery_app.AsyncResult(task_id)
        status = task.state

        if status == "SUCCESS":
            return {"status": status, **task.result}
        if status == "FAILURE":
            return {"status": status, "error": "Не удалось пересчитать KPI"}

        return {"status": status}
    except RedisError:
        return JSONResponse(
            status_code=503,
            content={"detail": "Хранилище статусов недоступно"},
        )
