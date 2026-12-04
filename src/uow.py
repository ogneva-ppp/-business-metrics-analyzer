from src.database import SessionLocal

from src.repositories.sale import SqlSaleRepository
from src.repositories.product import SqlProductRepository
from src.repositories.kpi import SqlKpiRepository
from src.repositories.user import SqlUserRepository


class UnitOfWork:
    """Управление репозиториями и транзакциями."""

    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory
        self.session = None

    def __enter__(self):
        if self.session is not None:
            raise RuntimeError("Транзакция уже открыта")

        self.session = self.session_factory()

        self.sales = SqlSaleRepository(self.session)
        self.products = SqlProductRepository(self.session)
        self.kpi = SqlKpiRepository(self.session)
        self.users = SqlUserRepository(self.session)

        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self.commit()
            else:
                self.rollback()

        except Exception:
            self.rollback()
            raise

        finally:
            self.session.close()
            self.session = None

        return False

    def flush(self) -> None:
        """Отправка изменений в БД без завершения транзакции."""
        self.session.flush()

    def commit(self) -> None:
        """Подтверждение изменений."""
        self.session.commit()

    def rollback(self) -> None:
        """Откат изменений."""
        self.session.rollback()
