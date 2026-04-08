"""Фикстуры для тестов."""

import pytest
from fastapi.testclient import TestClient

from sales_aggregator.main import app
from sales_aggregator.services.storage import storage


@pytest.fixture(autouse=True)
def clear_storage():
    """Очищать хранилище перед каждым тестом."""
    storage.clear()
    yield
    storage.clear()


@pytest.fixture
def client():
    """TestClient для FastAPI."""
    return TestClient(app)


@pytest.fixture
def sample_sales() -> list[dict]:
    """Примерные продажи для тестов."""
    return [
        {
            "order_id": "ORD-001",
            "marketplace": "ozon",
            "product_name": "Кабель USB-C",
            "quantity": 3,
            "price": 450.00,
            "cost_price": 120.00,
            "status": "delivered",
            "sold_at": "2025-03-01",
        },
        {
            "order_id": "ORD-002",
            "marketplace": "wildberries",
            "product_name": "Чехол для iPhone 15",
            "quantity": 1,
            "price": 1200.00,
            "cost_price": 350.00,
            "status": "delivered",
            "sold_at": "2025-03-01",
        },
        {
            "order_id": "ORD-003",
            "marketplace": "ozon",
            "product_name": "Наушники TWS",
            "quantity": 2,
            "price": 2500.00,
            "cost_price": 800.00,
            "status": "delivered",
            "sold_at": "2025-03-02",
        },
        {
            "order_id": "ORD-004",
            "marketplace": "yandex_market",
            "product_name": "Зарядное устройство 65W",
            "quantity": 1,
            "price": 1800.00,
            "cost_price": 600.00,
            "status": "returned",
            "sold_at": "2025-03-02",
        },
        {
            "order_id": "ORD-005",
            "marketplace": "wildberries",
            "product_name": "Кабель USB-C",
            "quantity": 5,
            "price": 450.00,
            "cost_price": 120.00,
            "status": "delivered",
            "sold_at": "2025-03-03",
        },
    ]
