"""Сервис агрегации данных с помощью Pandas."""

from datetime import date
from typing import Optional

import pandas as pd

from sales_aggregator.models.analytics import (
    GroupedSummary,
    SummaryMetrics,
    TopProductItem,
)
from sales_aggregator.models.sale import MarketplaceEnum


def _compute_metrics(df: pd.DataFrame) -> SummaryMetrics:
    """Вычислить агрегированные метрики по DataFrame."""
    delivered = df[df["status"] == "delivered"]
    returned = df[df["status"] == "returned"]

    total_revenue = float((delivered["price"] * delivered["quantity"]).sum())
    total_cost = float((delivered["cost_price"] * delivered["quantity"]).sum())
    gross_profit = total_revenue - total_cost
    margin_percent = (gross_profit / total_revenue * 100) if total_revenue > 0 else 0.0

    total_orders = int(delivered["order_id"].nunique())
    avg_order_value = (total_revenue / total_orders) if total_orders > 0 else 0.0

    delivered_count = int(delivered["order_id"].nunique())
    returned_count = int(returned["order_id"].nunique())
    denominator = delivered_count + returned_count
    return_rate = (returned_count / denominator * 100) if denominator > 0 else 0.0

    return SummaryMetrics(
        total_revenue=round(total_revenue, 2),
        total_cost=round(total_cost, 2),
        gross_profit=round(gross_profit, 2),
        margin_percent=round(margin_percent, 2),
        total_orders=total_orders,
        avg_order_value=round(avg_order_value, 2),
        return_rate=round(return_rate, 2),
    )


def compute_summary(
    sales: list[dict],
    date_from: date,
    date_to: date,
    marketplace: Optional[MarketplaceEnum] = None,
    group_by: Optional[str] = None,
) -> tuple[Optional[SummaryMetrics], Optional[list[GroupedSummary]]]:
    """
    Вычислить агрегированные метрики.

    Возвращает (overall, groups):
    - Если group_by задан — overall=None, groups=список.
    - Иначе — overall=метрики, groups=None.
    """
    if not sales:
        empty = SummaryMetrics(
            total_revenue=0,
            total_cost=0,
            gross_profit=0,
            margin_percent=0,
            total_orders=0,
            avg_order_value=0,
            return_rate=0,
        )
        if group_by:
            return None, []
        return empty, None

    df = pd.DataFrame(sales)
    df["sold_at"] = pd.to_datetime(df["sold_at"]).dt.date

    # Фильтрация по периоду
    df = df[(df["sold_at"] >= date_from) & (df["sold_at"] <= date_to)]

    # Фильтрация по маркетплейсу
    if marketplace is not None:
        df = df[df["marketplace"] == marketplace.value]

    if df.empty:
        empty = SummaryMetrics(
            total_revenue=0,
            total_cost=0,
            gross_profit=0,
            margin_percent=0,
            total_orders=0,
            avg_order_value=0,
            return_rate=0,
        )
        if group_by:
            return None, []
        return empty, None

    if group_by is None:
        return _compute_metrics(df), None

    # Группировка
    if group_by == "date":
        group_col = "sold_at"
    elif group_by in ("marketplace", "status"):
        group_col = group_by
    else:
        return _compute_metrics(df), None

    groups: list[GroupedSummary] = []
    for group_val, group_df in df.groupby(group_col):
        metrics = _compute_metrics(group_df)
        groups.append(GroupedSummary(group=str(group_val), metrics=metrics))

    return None, groups


def compute_top_products(
    sales: list[dict],
    date_from: date,
    date_to: date,
    sort_by: str = "revenue",
    limit: int = 10,
) -> list[TopProductItem]:
    """Вычислить топ продуктов за период."""
    if not sales:
        return []

    df = pd.DataFrame(sales)
    df["sold_at"] = pd.to_datetime(df["sold_at"]).dt.date

    # Только delivered-заказы за указанный период
    df = df[
        (df["sold_at"] >= date_from)
        & (df["sold_at"] <= date_to)
        & (df["status"] == "delivered")
    ]

    if df.empty:
        return []

    df["revenue"] = df["price"] * df["quantity"]
    df["profit"] = (df["price"] - df["cost_price"]) * df["quantity"]

    grouped = df.groupby("product_name").agg(
        total_revenue=("revenue", "sum"),
        total_quantity=("quantity", "sum"),
        total_profit=("profit", "sum"),
    ).reset_index()

    sort_column_map = {
        "revenue": "total_revenue",
        "quantity": "total_quantity",
        "profit": "total_profit",
    }
    sort_col = sort_column_map.get(sort_by, "total_revenue")
    grouped = grouped.sort_values(sort_col, ascending=False).head(limit)

    return [
        TopProductItem(
            product_name=row["product_name"],
            total_revenue=round(float(row["total_revenue"]), 2),
            total_quantity=int(row["total_quantity"]),
            total_profit=round(float(row["total_profit"]), 2),
        )
        for _, row in grouped.iterrows()
    ]
