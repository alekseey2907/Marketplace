"""Тесты для API Sales Aggregator."""

import io
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient


class TestPostSales:
    """Тесты POST /sales."""

    def test_add_single_sale(self, client: TestClient, sample_sales: list[dict]):
        response = client.post("/sales", json=[sample_sales[0]])
        assert response.status_code == 200
        data = response.json()
        assert data["added"] == 1

    def test_add_batch_sales(self, client: TestClient, sample_sales: list[dict]):
        response = client.post("/sales", json=sample_sales)
        assert response.status_code == 200
        data = response.json()
        assert data["added"] == 5

    def test_add_empty_list(self, client: TestClient):
        response = client.post("/sales", json=[])
        assert response.status_code == 400

    def test_invalid_marketplace(self, client: TestClient):
        sale = {
            "order_id": "ORD-100",
            "marketplace": "aliexpress",
            "product_name": "Товар",
            "quantity": 1,
            "price": 100,
            "cost_price": 50,
            "status": "delivered",
            "sold_at": "2025-03-01",
        }
        response = client.post("/sales", json=[sale])
        assert response.status_code == 422

    def test_invalid_price_zero(self, client: TestClient):
        sale = {
            "order_id": "ORD-100",
            "marketplace": "ozon",
            "product_name": "Товар",
            "quantity": 1,
            "price": 0,
            "cost_price": 50,
            "status": "delivered",
            "sold_at": "2025-03-01",
        }
        response = client.post("/sales", json=[sale])
        assert response.status_code == 422

    def test_invalid_quantity_zero(self, client: TestClient):
        sale = {
            "order_id": "ORD-100",
            "marketplace": "ozon",
            "product_name": "Товар",
            "quantity": 0,
            "price": 100,
            "cost_price": 50,
            "status": "delivered",
            "sold_at": "2025-03-01",
        }
        response = client.post("/sales", json=[sale])
        assert response.status_code == 422

    def test_future_date(self, client: TestClient):
        sale = {
            "order_id": "ORD-100",
            "marketplace": "ozon",
            "product_name": "Товар",
            "quantity": 1,
            "price": 100,
            "cost_price": 50,
            "status": "delivered",
            "sold_at": "2099-12-31",
        }
        response = client.post("/sales", json=[sale])
        assert response.status_code == 422


class TestGetSales:
    """Тесты GET /sales."""

    def test_get_empty(self, client: TestClient):
        response = client.get("/sales")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []

    def test_get_with_data(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get("/sales")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5

    def test_filter_by_marketplace(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get("/sales?marketplace=ozon")
        assert response.status_code == 200
        data = response.json()
        assert all(s["marketplace"] == "ozon" for s in data["items"])

    def test_filter_by_status(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get("/sales?status=returned")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["order_id"] == "ORD-004"

    def test_filter_by_date_range(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get("/sales?date_from=2025-03-02&date_to=2025-03-02")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2

    def test_pagination(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get("/sales?page=1&page_size=2")
        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5
        assert data["pages"] == 3

    def test_pagination_page_2(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get("/sales?page=2&page_size=2")
        data = response.json()
        assert len(data["items"]) == 2


class TestAnalyticsSummary:
    """Тесты GET /analytics/summary."""

    def test_summary_empty(self, client: TestClient):
        response = client.get("/analytics/summary?date_from=2025-03-01&date_to=2025-03-31")
        assert response.status_code == 200
        data = response.json()
        assert data["overall"]["total_revenue"] == 0

    def test_summary_with_data(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get("/analytics/summary?date_from=2025-03-01&date_to=2025-03-31")
        assert response.status_code == 200
        data = response.json()
        assert data["overall"]["total_revenue"] > 0
        assert data["overall"]["total_orders"] > 0

    def test_summary_group_by_marketplace(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get(
            "/analytics/summary?date_from=2025-03-01&date_to=2025-03-31&group_by=marketplace"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["groups"] is not None
        assert data["overall"] is None
        marketplaces = {g["group"] for g in data["groups"]}
        assert "ozon" in marketplaces

    def test_summary_group_by_date(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get(
            "/analytics/summary?date_from=2025-03-01&date_to=2025-03-31&group_by=date"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["groups"] is not None

    def test_summary_filter_marketplace(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get(
            "/analytics/summary?date_from=2025-03-01&date_to=2025-03-31&marketplace=ozon"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["overall"]["total_orders"] == 2  # ORD-001 и ORD-003

    def test_summary_invalid_date_range(self, client: TestClient):
        response = client.get("/analytics/summary?date_from=2025-03-31&date_to=2025-03-01")
        assert response.status_code == 400

    def test_summary_metrics_values(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get("/analytics/summary?date_from=2025-03-01&date_to=2025-03-31")
        data = response.json()
        overall = data["overall"]
        # 4 delivered заказа: ORD-001, ORD-002, ORD-003, ORD-005
        # revenue = (450*3) + (1200*1) + (2500*2) + (450*5) = 1350 + 1200 + 5000 + 2250 = 9800
        assert overall["total_revenue"] == 9800.0
        # cost = (120*3) + (350*1) + (800*2) + (120*5) = 360 + 350 + 1600 + 600 = 2910
        assert overall["total_cost"] == 2910.0
        assert overall["gross_profit"] == 9800.0 - 2910.0
        assert overall["total_orders"] == 4
        assert overall["return_rate"] > 0  # 1 returned из 5


class TestTopProducts:
    """Тесты GET /analytics/top-products."""

    def test_top_products_empty(self, client: TestClient):
        response = client.get("/analytics/top-products?date_from=2025-03-01&date_to=2025-03-31")
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []

    def test_top_products_with_data(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get("/analytics/top-products?date_from=2025-03-01&date_to=2025-03-31")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) > 0
        # Первый элемент должен иметь наибольшую выручку
        revenues = [item["total_revenue"] for item in data["items"]]
        assert revenues == sorted(revenues, reverse=True)

    def test_top_products_sort_by_quantity(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get(
            "/analytics/top-products?date_from=2025-03-01&date_to=2025-03-31&sort_by=quantity"
        )
        assert response.status_code == 200
        data = response.json()
        quantities = [item["total_quantity"] for item in data["items"]]
        assert quantities == sorted(quantities, reverse=True)

    def test_top_products_limit(self, client: TestClient, sample_sales: list[dict]):
        client.post("/sales", json=sample_sales)
        response = client.get(
            "/analytics/top-products?date_from=2025-03-01&date_to=2025-03-31&limit=2"
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 2


class TestSummaryUSD:
    """Тесты GET /analytics/summary-usd."""

    @patch("sales_aggregator.services.currency.currency_service.get_usd_rate")
    def test_summary_usd(self, mock_rate, client: TestClient, sample_sales: list[dict]):
        mock_rate.return_value = 90.0
        client.post("/sales", json=sample_sales)
        response = client.get("/analytics/summary-usd?date_from=2025-03-01&date_to=2025-03-31")
        assert response.status_code == 200
        data = response.json()
        assert data["usd_rate"] == 90.0
        # revenue в RUB = 9800, в USD = 9800 / 90 ≈ 108.89
        assert data["overall"]["total_revenue"] == pytest.approx(108.89, abs=0.1)

    @patch("sales_aggregator.services.currency.currency_service.get_usd_rate")
    def test_summary_usd_api_unavailable(self, mock_rate, client: TestClient):
        mock_rate.side_effect = RuntimeError("API недоступен")
        response = client.get("/analytics/summary-usd?date_from=2025-03-01&date_to=2025-03-31")
        assert response.status_code == 503


class TestUploadCSV:
    """Тесты POST /analytics/upload-csv."""

    def test_upload_valid_csv(self, client: TestClient):
        csv_content = (
            "order_id,marketplace,product_name,quantity,price,cost_price,status,sold_at\n"
            "ORD-100,ozon,Товар А,2,500.00,150.00,delivered,2025-03-01\n"
            "ORD-101,wildberries,Товар Б,1,1000.00,300.00,delivered,2025-03-02\n"
        )
        files = {"file": ("test.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
        response = client.post("/analytics/upload-csv", files=files)
        assert response.status_code == 200
        data = response.json()
        assert data["loaded"] == 2
        assert data["errors_count"] == 0

    def test_upload_csv_with_errors(self, client: TestClient):
        csv_content = (
            "order_id,marketplace,product_name,quantity,price,cost_price,status,sold_at\n"
            "ORD-100,ozon,Товар А,2,500.00,150.00,delivered,2025-03-01\n"
            "ORD-101,INVALID_MP,Товар Б,1,1000.00,300.00,delivered,2025-03-02\n"
            "ORD-102,ozon,Товар В,0,500.00,150.00,delivered,2025-03-03\n"
        )
        files = {"file": ("test.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
        response = client.post("/analytics/upload-csv", files=files)
        assert response.status_code == 200
        data = response.json()
        assert data["loaded"] == 1
        assert data["errors_count"] == 2

    def test_upload_csv_missing_columns(self, client: TestClient):
        csv_content = "order_id,price\nORD-100,500\n"
        files = {"file": ("test.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
        response = client.post("/analytics/upload-csv", files=files)
        assert response.status_code == 400

    def test_upload_non_csv(self, client: TestClient):
        files = {"file": ("test.txt", io.BytesIO(b"not csv"), "text/plain")}
        response = client.post("/analytics/upload-csv", files=files)
        assert response.status_code == 400

    def test_upload_csv_data_persists(self, client: TestClient):
        csv_content = (
            "order_id,marketplace,product_name,quantity,price,cost_price,status,sold_at\n"
            "ORD-200,ozon,Товар X,1,999.00,300.00,delivered,2025-03-15\n"
        )
        files = {"file": ("test.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
        client.post("/analytics/upload-csv", files=files)

        # Проверяем, что данные действительно сохранились
        response = client.get("/sales")
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["order_id"] == "ORD-200"
