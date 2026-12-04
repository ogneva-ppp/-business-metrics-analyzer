from abc import ABC, abstractmethod
from typing import Generic, TypeVar


T = TypeVar("T")


class AbstractRepository(ABC, Generic[T]):
    """Базовый интерфейс репозитория."""

    @abstractmethod
    def add(self, entity: T) -> None:
        """Добавление записи."""
        ...

    @abstractmethod
    def get(self, entity_id: int) -> T | None:
        """Получение записи по идентификатору."""
        ...

    @abstractmethod
    def delete(self, entity_id: int) -> None:
        """Удаление записи по идентификатору."""
        ...
