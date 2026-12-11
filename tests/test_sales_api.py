from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.api import main as api
from src.database import Base
from src.models import Product, User
from src.uow import UnitOfWork


def test_sales_api_and_manager_deletion(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    try:
        Base.metadata.create_all(engine)
        sessions = sessionmaker(bind=engine)

        with sessions.begin() as session:
            session.add_all([
                Product(id=1, name="Тестовый товар", category="Тест", price=25),
                User(
                    id=1,
                    username="manager",
                    email="manager@example.test",
                    password_hash="test",
                    role="manager",
                ),
            ])

        monkeypatch.setattr(api, "UnitOfWork", lambda: UnitOfWork(sessions))

        sale = {
            "sale_date": "2026-01-05",
            "month": "2026-01",
            "revenue": "100.00",
            "cost": "25.00",
            "orders_count": 4,
            "product_id": 1,
            "manager_id": 1,
        }

        with TestClient(api.app) as client:
            invalid = client.post("/sales", json={**sale, "revenue": "0"})
            assert invalid.status_code == 422

            missing_product = client.post("/sales", json={**sale, "product_id": 999})
            assert missing_product.status_code == 422
            assert missing_product.json()["field"] == "product_id"

            created = client.post("/sales", json=sale)
            assert created.status_code == 201
            sale_id = created.json()["id"]

            listed = client.get("/sales", params={"month": "2026-01"})
            assert listed.status_code == 200
            assert [item["id"] for item in listed.json()] == [sale_id]

            updated = client.put(f"/sales/{sale_id}", json={"orders_count": 5})
            assert updated.status_code == 200
            assert updated.json()["orders_count"] == 5

            assert client.delete("/managers/1").status_code == 409
            assert client.delete(f"/sales/{sale_id}").status_code == 204
            assert client.get(f"/sales/{sale_id}").status_code == 404
            assert client.delete("/managers/1").status_code == 204
    finally:
        engine.dispose()
