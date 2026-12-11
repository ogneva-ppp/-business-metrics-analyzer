from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.user import User
from src.repositories.base import AbstractRepository


class SqlUserRepository(AbstractRepository[User]):
    """Репозиторий для работы с пользователями и менеджерами."""

    def __init__(self, session: Session):
        self.session = session

    def add(self, user: User) -> None:
        self.session.add(user)

    def get(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def delete(self, user_id: int) -> None:
        user = self.get(user_id)

        if user is not None:
            self.session.delete(user)

    def list_all(self) -> list[User]:
        stmt = select(User).order_by(User.id)
        return list(self.session.scalars(stmt).all())

    def list_by_role(self, role: str) -> list[User]:
        stmt = (
            select(User)
            .where(User.role == role)
            .order_by(User.id)
        )
        return list(self.session.scalars(stmt).all())

    def get_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return self.session.execute(stmt).scalar_one_or_none()

    def has_sales(self, user_id: int) -> bool:
        from src.models.sale import Sale

        stmt = select(Sale.id).where(
            Sale.manager_id == user_id
        ).limit(1)

        return self.session.scalar(stmt) is not None
