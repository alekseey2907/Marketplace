"""Pydantic-модели для ответов аналитики."""

from typing import Optional

from pydantic import BaseModel, Field


class SummaryMetrics(BaseModel):
    """Агрегированные метрики за период."""

    total_revenue: float = Field(..., description="Сумма (price * quantity) для delivered")
    total_cost: float = Field(..., description="Сумма (cost_price * quantity) для delivered")
    gross_profit: float = Field(..., description="revenue - cost")
    margin_percent: float = Field(..., description="(gross_profit / revenue) * 100")
    total_orders: int = Field(..., description="Количество уникальных order_id")
    avg_order_value: float = Field(..., description="Средний чек (revenue / total_orders)")
    return_rate: float = Field(..., description="Доля возвратов (returned / (delivered + returned)) * 100")


class GroupedSummary(BaseModel):
    """Метрики с группировкой."""

    group: str = Field(..., description="Значение группы (marketplace / date / status)")
    metrics: SummaryMetrics


class SummaryResponse(BaseModel):
    """Ответ эндпоинта summary — либо общие метрики, либо сгруппированные."""

    overall: Optional[SummaryMetrics] = None
    groups: Optional[list[GroupedSummary]] = None


class TopProductItem(BaseModel):
    """Один элемент топ-продуктов."""

    product_name: str
    total_revenue: float
    total_quantity: int
    total_profit: float


class TopProductsResponse(BaseModel):
    """Ответ эндпоинта top-products."""

    items: list[TopProductItem]


class SummaryUSDResponse(BaseModel):
    """Ответ summary в USD."""

    usd_rate: float = Field(..., description="Курс USD/RUB, использованный для конвертации")
    overall: Optional[SummaryMetrics] = None
    groups: Optional[list[GroupedSummary]] = None
