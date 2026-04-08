"""Роутер для CRUD-операций с продажами."""

import io
import logging
import math
from datetime import date
from typing import Optional

import pandas as pd
from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from pydantic import ValidationError

from sales_aggregator.models.sale import (
    CSVUploadResponse,
    MarketplaceEnum,
    SaleCreate,
    SaleResponse,
    SalesBatchResponse,
    SalesListResponse,
    StatusEnum,
)
from sales_aggregator.services.storage import storage

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sales", tags=["Продажи"])


@router.post(
    "",
    response_model=SalesBatchResponse,
    summary="Добавить продажи",
    description="Добавление одной или нескольких продаж (batch).",
)
async def create_sales(sales: list[SaleCreate]) -> SalesBatchResponse:
    """Добавить список продаж."""
    if not sales:
        raise HTTPException(status_code=400, detail="Список продаж не может быть пустым")

    added = storage.add_sales(sales)
    logger.info("Добавлено %d продаж", added)
    return SalesBatchResponse(added=added)


@router.get(
    "",
    response_model=SalesListResponse,
    summary="Получить продажи",
    description="Получение списка продаж с фильтрацией и пагинацией.",
)
async def get_sales(
    marketplace: Optional[MarketplaceEnum] = Query(None, description="Фильтр по маркетплейсу"),
    status: Optional[StatusEnum] = Query(None, description="Фильтр по статусу"),
    date_from: Optional[date] = Query(None, description="Начало периода (YYYY-MM-DD)"),
    date_to: Optional[date] = Query(None, description="Конец периода (YYYY-MM-DD)"),
    page: int = Query(1, ge=1, description="Номер страницы"),
    page_size: int = Query(20, ge=1, le=100, description="Размер страницы"),
) -> SalesListResponse:
    """Получить продажи с фильтрацией и пагинацией."""
    all_sales = storage.get_sales(
        marketplace=marketplace,
        status=status,
        date_from=date_from,
        date_to=date_to,
    )

    total = len(all_sales)
    pages = math.ceil(total / page_size) if total > 0 else 1
    offset = (page - 1) * page_size
    items = all_sales[offset : offset + page_size]

    return SalesListResponse(
        items=[SaleResponse(**s) for s in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )
