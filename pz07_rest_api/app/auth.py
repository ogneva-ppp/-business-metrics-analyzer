import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.models import ErrorResponse, LoginRequest, TokenResponse


# Для локального учебного запуска ключ создаётся на время работы процесса.
# Можно задать постоянный случайный ключ в JWT_SECRET через переменную окружения.
SECRET_KEY = os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
ALGORITHM = "HS256"
TOKEN_MINUTES = 30
DEMO_USERNAME = os.getenv("DEMO_USERNAME", "admin")
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "secret")

bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="BearerAuth",
    bearerFormat="JWT",
    description="JWT из POST /api/v1/auth/login. В Swagger вставьте сам токен.",
)
router = APIRouter(prefix="/api/v1/auth", tags=["Аутентификация"])


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Отсутствует или недействителен токен либо неверные учётные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )


def create_access_token(username: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": username,
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def auth_required(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized()
    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require_exp": True, "require_sub": True},
        )
        username = payload.get("sub")
        if username != DEMO_USERNAME:
            raise unauthorized()
    except JWTError:
        raise unauthorized()
    return username


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Получить JWT",
    description="Для локального учебного запуска: admin / secret. Токен действует 30 минут.",
    responses={401: {"model": ErrorResponse, "description": "Неверные учётные данные"}},
)
def login(data: LoginRequest) -> TokenResponse:
    valid_username = secrets.compare_digest(
        data.username.encode("utf-8"), DEMO_USERNAME.encode("utf-8")
    )
    valid_password = secrets.compare_digest(
        data.password.encode("utf-8"), DEMO_PASSWORD.encode("utf-8")
    )
    if not (valid_username and valid_password):
        raise unauthorized()
    return TokenResponse(access_token=create_access_token(data.username))
