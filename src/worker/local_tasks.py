import logging
from decimal import Decimal
from threading import Lock
from time import perf_counter_ns
from uuid import uuid4

from sqlalchemy.exc import OperationalError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.domain.exceptions import NotFoundError
from src.services.kpi_service import KpiService
from src.uow import UnitOfWork


logger = logging.getLogger(__name__)
lock = Lock()
jobs: dict[str, dict] = {}


def reserve_task() -> str:
    task_id = str(uuid4())
    with lock:
        jobs[task_id] = {"status": "PENDING"}
    return task_id


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, max=4),
    retry=retry_if_exception_type(OperationalError),
    reraise=True,
)
def calculate_with_retry(month: str) -> dict[str, Decimal]:
    return KpiService(UnitOfWork()).calculate_for_month(month)


def run_task(task_id: str, month: str) -> None:
    with lock:
        jobs[task_id] = {"status": "STARTED"}

    try:
        metrics = calculate_with_retry(month)
        result = {
            "status": "SUCCESS",
            "result": {name: str(value) for name, value in metrics.items()},
            "finished_ns": perf_counter_ns(),
        }
    except Exception:
        logger.exception("Ошибка фонового пересчёта KPI %s", task_id)
        result = {"status": "FAILURE", "error": "Не удалось пересчитать KPI"}

    with lock:
        jobs[task_id] = result


def task_status(task_id: str) -> dict:
    with lock:
        job = jobs.get(task_id)
        if job is None:
            raise NotFoundError("Задача не найдена")
        return job.copy()
