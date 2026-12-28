from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app import auth, routes
from app.main import app


BASE = "/api/v1/customers"
LOGIN = "/api/v1/auth/login"
CUSTOMER = {
    "name": "Иван Петров",
    "email": "ivan@example.com",
    "phone": "+79001234567",
    "segment": "VIP",
}


@pytest.fixture
def client():
    with routes.db_lock:
        routes.customers_db.clear()
        routes.next_id = 1
    with TestClient(app) as test_client:
        yield test_client
    with routes.db_lock:
        routes.customers_db.clear()
        routes.next_id = 1


@pytest.fixture
def headers(client):
    response = client.post(
        LOGIN, json={"username": auth.DEMO_USERNAME, "password": auth.DEMO_PASSWORD}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def add_customer(client, headers, **values):
    response = client.post(BASE, headers=headers, json={**CUSTOMER, **values})
    assert response.status_code == 201
    return response.json()


def test_login_success(client):
    response = client.post(
        LOGIN, json={"username": auth.DEMO_USERNAME, "password": auth.DEMO_PASSWORD}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 1800
    payload = jwt.decode(data["access_token"], auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
    assert payload["sub"] == auth.DEMO_USERNAME
    assert payload["exp"] - payload["iat"] == 1800


@pytest.mark.parametrize("data", [
    {"username": "unknown", "password": "secret"},
    {"username": "admin", "password": "wrong"},
])
def test_bad_credentials(client, data):
    response = client.post(LOGIN, json=data)
    assert response.status_code == 401


def test_protected_endpoint_with_valid_token(client, headers):
    response = client.get(BASE, headers=headers)
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("method,path", [
    ("GET", BASE),
    ("GET", f"{BASE}/1"),
    ("POST", BASE),
    ("PUT", f"{BASE}/1"),
    ("DELETE", f"{BASE}/1"),
])
def test_crud_requires_token(client, method, path):
    options = {"json": CUSTOMER} if method in {"POST", "PUT"} else {}
    response = client.request(method, path, **options)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_invalid_token(client):
    assert client.get(BASE, headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_wrong_auth_scheme(client):
    assert client.get(BASE, headers={"Authorization": "Basic invalid"}).status_code == 401


def test_expired_token(client):
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": auth.DEMO_USERNAME, "exp": now - timedelta(seconds=10)},
        auth.SECRET_KEY,
        algorithm=auth.ALGORITHM,
    )
    assert client.get(BASE, headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_token_wrong_subject(client):
    token = auth.create_access_token("another-user")
    assert client.get(BASE, headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_create_customer(client, headers):
    response = client.post(BASE, headers=headers, json=CUSTOMER)
    assert response.status_code == 201
    assert response.json() == {"id": 1, **CUSTOMER}
    assert response.headers["location"] == f"{BASE}/1"


def test_get_list(client, headers):
    add_customer(client, headers)
    add_customer(client, headers, email="anna@example.com", name="Анна Иванова")
    response = client.get(BASE, headers=headers)
    assert response.status_code == 200
    assert [customer["id"] for customer in response.json()] == [1, 2]


def test_get_customer_by_id(client, headers):
    created = add_customer(client, headers)
    response = client.get(f"{BASE}/{created['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json() == created


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_missing_customer(client, headers, method):
    options = {"json": CUSTOMER} if method == "PUT" else {}
    response = client.request(method, f"{BASE}/999", headers=headers, **options)
    assert response.status_code == 404


def test_update_customer(client, headers):
    created = add_customer(client, headers)
    updated = {**CUSTOMER, "name": "Иван Сидоров", "segment": "Corporate"}
    response = client.put(f"{BASE}/{created['id']}", headers=headers, json=updated)
    assert response.status_code == 200
    assert response.json() == {"id": created["id"], **updated}
    assert client.get(f"{BASE}/{created['id']}", headers=headers).json() == response.json()


def test_update_requires_all_fields(client, headers):
    created = add_customer(client, headers)
    response = client.put(f"{BASE}/{created['id']}", headers=headers, json={"name": "Иван"})
    assert response.status_code == 422


def test_delete_customer(client, headers):
    created = add_customer(client, headers)
    path = f"{BASE}/{created['id']}"
    response = client.delete(path, headers=headers)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(path, headers=headers).status_code == 404
    assert client.get(BASE, headers=headers).json() == []
    assert add_customer(client, headers)["id"] == 2


@pytest.mark.parametrize("invalid", [
    {"email": "incorrect-email"},
    {"name": " "},
    {"phone": "abc"},
    {"segment": "Unknown"},
    {"id": 100},
])
def test_customer_validation(client, headers, invalid):
    response = client.post(BASE, headers=headers, json={**CUSTOMER, **invalid})
    assert response.status_code == 422
    assert client.get(BASE, headers=headers).json() == []


def test_duplicate_email(client, headers):
    add_customer(client, headers)
    response = client.post(BASE, headers=headers, json={**CUSTOMER, "email": "IVAN@example.com"})
    assert response.status_code == 409


def test_update_to_duplicate_email(client, headers):
    add_customer(client, headers)
    second = add_customer(client, headers, email="second@example.com")
    response = client.put(f"{BASE}/{second['id']}", headers=headers, json=CUSTOMER)
    assert response.status_code == 409


def test_pagination_and_filter(client, headers):
    add_customer(client, headers)
    add_customer(client, headers, email="anna@example.com", segment="Standard")
    third = add_customer(client, headers, email="alex@example.com")
    response = client.get(BASE, headers=headers, params={"skip": 1, "limit": 1, "segment": "VIP"})
    assert response.status_code == 200
    assert response.json() == [third]


@pytest.mark.parametrize("params", [{"skip": -1}, {"limit": 0}, {"limit": 101}, {"segment": "wrong"}])
def test_invalid_pagination(client, headers, params):
    assert client.get(BASE, headers=headers, params=params).status_code == 422


def test_openapi_and_documentation(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    schema = client.get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["BearerAuth"]["scheme"] == "bearer"
    assert schema["components"]["securitySchemes"]["BearerAuth"]["bearerFormat"] == "JWT"
    assert "security" not in schema["paths"][LOGIN]["post"]
    for path in (BASE, BASE + "/{customer_id}"):
        for operation in schema["paths"][path].values():
            assert {"BearerAuth": []} in operation["security"]
