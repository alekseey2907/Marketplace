"""Pydantic-модели для представления продаж."""

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class MarketplaceEnum(str, Enum):
    """Допустимые маркетплейсы."""

    ozon = "ozon"
    wildberries = "wildberries"
    yandex_market = "yandex_market"


class StatusEnum(str, Enum):
    """Допустимые статусы заказа."""

    delivered = "delivered"
    returned = "returned"
    cancelled = "cancelled"


class SaleCreate(BaseModel):
    """Модель для создания продажи."""

    order_id: str = Field(..., min_length=1, description="Уникальный идентификатор заказа")
    marketplace: MarketplaceEnum = Field(..., description="Маркетплейс (ozon, wildberries, yandex_market)")
    product_name: str = Field(..., min_length=1, description="Название товара")
    quantity: int = Field(..., ge=1, description="Количество (>= 1)")
    price: float = Field(..., gt=0, description="Цена за штуку, руб. (> 0)")
    cost_price: float = Field(..., gt=0, description="Себестоимость за штуку, руб. (> 0)")
    status: StatusEnum = Field(..., description="Статус заказа (delivered, returned, cancelled)")
    sold_at: date = Field(..., description="Дата продажи (YYYY-MM-DD)")

    @field_validator("sold_at")
    @classmethod
    def sold_at_not_in_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Дата продажи не может быть в будущем")
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "order_id": "ORD-001",
                    "marketplace": "ozon",
                    "product_name": "Кабель USB-C",
                    "quantity": 3,
                    "price": 450.00,
                    "cost_price": 120.00,
                    "status": "delivered",
                    "sold_at": "2025-03-15",
                }
            ]
        }
    }


class SaleResponse(SaleCreate):
    """Модель продажи в ответе API."""

    pass


class SalesBatchResponse(BaseModel):
    """Ответ на batch-загрузку продаж."""

    added: int = Field(..., description="Количество добавленных записей")


class SalesListResponse(BaseModel):
    """Ответ со списком продаж и пагинацией."""

    items: list[SaleResponse]
    total: int = Field(..., description="Общее количество записей (с учётом фильтров)")
    page: int
    page_size: int
    pages: int = Field(..., description="Общее количество страниц")


class CSVUploadResponse(BaseModel):
    """Ответ на загрузку CSV."""

    loaded: int = Field(..., description="Количество успешно загруженных строк")
    errors_count: int = Field(..., description="Количество ошибок")
    errors: list[dict] = Field(default_factory=list, description="Список ошибок с номерами строк")
