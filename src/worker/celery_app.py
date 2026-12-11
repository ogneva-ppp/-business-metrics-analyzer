import os
from time import perf_counter_ns

from celery import Celery
from sqlalchemy.exc import OperationalError

from src.services.kpi_service import KpiService
from src.uow import UnitOfWork


celery_app = Celery(
    "business_metrics",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1"),
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_track_started=True,
    task_default_queue=os.getenv("KPI_QUEUE", "bma.kpi.a1"),
    broker_connection_retry_on_startup=True,
    result_expires=3600,
)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=int(os.getenv("KPI_RETRY_DELAY", "10")),
)
def recalculate_kpi(self, month: str) -> dict:
    try:
        metrics = KpiService(UnitOfWork()).calculate_for_month(month)
    except OperationalError as error:
        raise self.retry(exc=error) from error

    return {
        "result": {name: str(value) for name, value in metrics.items()},
        "finished_ns": perf_counter_ns(),
    }
