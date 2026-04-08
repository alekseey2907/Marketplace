"""Роутер аналитических эндпоинтов."""

import io
import logging
from datetime import date
from typing import Literal, Optional

import pandas as pd
from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from pydantic import ValidationError

from sales_aggregator.models.analytics import (
    GroupedSummary,
    SummaryMetrics,
    SummaryResponse,
    SummaryUSDResponse,
    TopProductsResponse,
)
from sales_aggregator.models.sale import (
    CSVUploadResponse,
    MarketplaceEnum,
    SaleCreate,
)
from sales_aggregator.services.aggregation import compute_summary, compute_top_products
from sales_aggregator.services.currency import currency_service
from sales_aggregator.services.storage import storage

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analytics", tags=["Аналитика"])


@router.get(
    "/summary",
    response_model=SummaryResponse,
    summary="Агрегированные метрики",
    description="Агрегированные метрики за период с опциональной группировкой.",
)
async def get_summary(
    date_from: date = Query(..., description="Начало периода (YYYY-MM-DD)"),
    date_to: date = Query(..., description="Конец периода (YYYY-MM-DD)"),
    marketplace: Optional[MarketplaceEnum] = Query(None, description="Фильтр по маркетплейсу"),
    group_by: Optional[Literal["marketplace", "date", "status"]] = Query(
        None, description="Группировка: marketplace | date | status"
    ),
) -> SummaryResponse:
    """Получить агрегированные метрики за период."""
    if date_from > date_to:
        raise HTTPException(status_code=400, detail="date_from не может быть позже date_to")

    all_sales = storage.get_all()
    overall, groups = compute_summary(
        sales=all_sales,
        date_from=date_from,
        date_to=date_to,
        marketplace=marketplace,
        group_by=group_by,
    )
    return SummaryResponse(overall=overall, groups=groups)


@router.get(
    "/top-products",
    response_model=TopProductsResponse,
    summary="Топ продуктов",
    description="Топ продуктов за период по выручке, количеству или прибыли.",
)
async def get_top_products(
    date_from: date = Query(..., description="Начало периода (YYYY-MM-DD)"),
    date_to: date = Query(..., description="Конец периода (YYYY-MM-DD)"),
    sort_by: Literal["revenue", "quantity", "profit"] = Query(
        "revenue", description="Сортировка: revenue | quantity | profit"
    ),
    limit: int = Query(10, ge=1, le=100, description="Количество продуктов"),
) -> TopProductsResponse:
    """Получить топ продуктов за период."""
    if date_from > date_to:
        raise HTTPException(status_code=400, detail="date_from не может быть позже date_to")

    all_sales = storage.get_all()
    items = compute_top_products(
        sales=all_sales,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        limit=limit,
    )
    return TopProductsResponse(items=items)


@router.get(
    "/summary-usd",
    response_model=SummaryUSDResponse,
    summary="Метрики в USD",
    description="Агрегированные метрики, конвертированные в USD по курсу ЦБ РФ.",
)
async def get_summary_usd(
    date_from: date = Query(..., description="Начало периода (YYYY-MM-DD)"),
    date_to: date = Query(..., description="Конец периода (YYYY-MM-DD)"),
    marketplace: Optional[MarketplaceEnum] = Query(None, description="Фильтр по маркетплейсу"),
    group_by: Optional[Literal["marketplace", "date", "status"]] = Query(
        None, description="Группировка: marketplace | date | status"
    ),
) -> SummaryUSDResponse:
    """Метрики в USD — конвертация по курсу ЦБ РФ."""
    if date_from > date_to:
        raise HTTPException(status_code=400, detail="date_from не может быть позже date_to")

    try:
        usd_rate = await currency_service.get_usd_rate()
    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Сервис курсов валют ЦБ РФ временно недоступен. Попробуйте позже.",
        )

    all_sales = storage.get_all()
    overall, groups = compute_summary(
        sales=all_sales,
        date_from=date_from,
        date_to=date_to,
        marketplace=marketplace,
        group_by=group_by,
    )

    def convert_metrics(m: SummaryMetrics) -> SummaryMetrics:
        return SummaryMetrics(
            total_revenue=round(m.total_revenue / usd_rate, 2),
            total_cost=round(m.total_cost / usd_rate, 2),
            gross_profit=round(m.gross_profit / usd_rate, 2),
            margin_percent=m.margin_percent,  # процент не конвертируется
            total_orders=m.total_orders,
            avg_order_value=round(m.avg_order_value / usd_rate, 2),
            return_rate=m.return_rate,  # процент не конвертируется
        )

    converted_overall = convert_metrics(overall) if overall else None
    converted_groups = None
    if groups is not None:
        converted_groups = [
            GroupedSummary(group=g.group, metrics=convert_metrics(g.metrics))
            for g in groups
        ]

    return SummaryUSDResponse(
        usd_rate=round(usd_rate, 4),
        overall=converted_overall,
        groups=converted_groups,
    )


@router.post(
    "/upload-csv",
    response_model=CSVUploadResponse,
    summary="Загрузка CSV",
    description="Загрузка продаж из CSV-файла с валидацией каждой строки.",
)
async def upload_csv(file: UploadFile = File(..., description="CSV-файл с продажами")) -> CSVUploadResponse:
    """Загрузить продажи из CSV-файла."""
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Файл должен иметь расширение .csv")

    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Ошибка при чтении CSV: {exc}")

    required_columns = {
        "order_id", "marketplace", "product_name", "quantity",
        "price", "cost_price", "status", "sold_at",
    }
    missing = required_columns - set(df.columns)
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Отсутствуют обязательные столбцы: {', '.join(sorted(missing))}",
        )

    valid_sales: list[SaleCreate] = []
    errors: list[dict] = []

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # +2: заголовок = строка 1, данные начинаются со строки 2
        try:
            sale = SaleCreate(
                order_id=str(row["order_id"]),
                marketplace=row["marketplace"],
                product_name=str(row["product_name"]),
                quantity=int(row["quantity"]),
                price=float(row["price"]),
                cost_price=float(row["cost_price"]),
                status=row["status"],
                sold_at=str(row["sold_at"]),
            )
            valid_sales.append(sale)
        except (ValidationError, ValueError, TypeError) as exc:
            error_messages = []
            if isinstance(exc, ValidationError):
                for err in exc.errors():
                    field = " -> ".join(str(loc) for loc in err["loc"])
                    error_messages.append(f"{field}: {err['msg']}")
            else:
                error_messages.append(str(exc))
            errors.append({"row": row_num, "errors": error_messages})

    if valid_sales:
        storage.add_sales(valid_sales)
        logger.info("Загружено %d продаж из CSV", len(valid_sales))

    return CSVUploadResponse(
        loaded=len(valid_sales),
        errors_count=len(errors),
        errors=errors,
    )
