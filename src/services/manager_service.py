from src.domain.exceptions import ConflictError, NotFoundError
from src.uow import UnitOfWork


class ManagerService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def delete(self, manager_id: int) -> None:
        with self.uow:
            manager = self.uow.users.get(manager_id)

            if manager is None or manager.role != "manager":
                raise NotFoundError(f"Менеджер {manager_id} не найден")

            if self.uow.users.has_sales(manager_id):
                raise ConflictError("Нельзя удалить менеджера, у которого есть продажи")

            self.uow.users.delete(manager_id)
