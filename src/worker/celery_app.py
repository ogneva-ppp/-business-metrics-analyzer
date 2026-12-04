import os
from time import perf_counter_ns

from celery import Celery
from sqlalchemy.exc import OperationalError

from src.services.kpi_service import KpiService
from src.uow import UnitOfWork


TASK_NAME = "bma.kpi.recalculate"

celery_app = Celery(
    "business_metrics",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1"),
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_track_started=True,
    task_default_queue=os.getenv("KPI_QUEUE", "bma.kpi.a2"),
    broker_connection_retry_on_startup=True,
    result_expires=3600,
)


@celery_app.task(
    name=TASK_NAME,
    autoretry_for=(OperationalError,),
    retry_kwargs={"max_retries": 3},
    default_retry_delay=int(os.getenv("KPI_RETRY_DELAY", "10")),
)
def run_kpi_job(month: str) -> dict:
    metrics = KpiService(UnitOfWork()).calculate_for_month(month)
    return {
        "result": {name: str(value) for name, value in metrics.items()},
        "finished_ns": perf_counter_ns(),
    }
