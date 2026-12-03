class DomainError(Exception):
    """Базовое доменное исключение."""
    pass


class ValidationError(DomainError):
    """Ошибка валидации данных."""

    def __init__(self, message: str, field: str | None = None):
        self.field = field
        super().__init__(message)


class NotFoundError(DomainError):
    """Запрашиваемая сущность не найдена."""
    pass


class ConflictError(DomainError):
    """Конфликт состояния данных."""
    pass


class ExternalServiceError(DomainError):
    """Ошибка внешнего сервиса."""
    pass
