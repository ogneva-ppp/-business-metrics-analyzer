from src.worker.celery_app import TASK_NAME, celery_app


class KpiTaskDispatcher:
    def submit(self, month: str) -> str:
        signature = celery_app.signature(
            TASK_NAME,
            kwargs={"month": month},
            immutable=True,
        )
        task = signature.apply_async(queue=celery_app.conf.task_default_queue)
        return task.id
