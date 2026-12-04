from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from markdown import markdown

from src.domain.exceptions import ConflictError, NotFoundError, ValidationError
from src.schemas.sale import SaleCreate, SaleRead, SaleUpdate
from src.services.manager_service import ManagerService
from src.services.sale_service import SaleService
from src.uow import UnitOfWork


app = FastAPI(title="Business Metrics Analyzer")

ANSWERS_FILE = Path(__file__).resolve().parents[2] / "docs" / "control_questions.md"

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
def list_sales(
    month: Annotated[str, Query(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")],
):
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
