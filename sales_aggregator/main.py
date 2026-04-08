"""Точка входа FastAPI-приложения Sales Aggregator."""

import logging
import sys

from fastapi import FastAPI

from sales_aggregator.routers import analytics, sales

# Настройка структурированного логирования (JSON-формат)
logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}',
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Sales Aggregator API",
    description=(
        "REST API для загрузки, хранения и агрегации данных о продажах с маркетплейсов.\n\n"
        "**Возможности:**\n"
        "- Добавление и просмотр продаж с фильтрацией и пагинацией\n"
        "- Агрегированная аналитика: выручка, прибыль, маржа, средний чек\n"
        "- Топ продуктов по выручке, количеству или прибыли\n"
        "- Конвертация метрик в USD по курсу ЦБ РФ\n"
        "- Загрузка данных из CSV-файлов"
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.include_router(sales.router)
app.include_router(analytics.router)


@app.get("/", tags=["Система"], summary="Проверка работоспособности")
async def root() -> dict:
    """Проверка работоспособности сервиса."""
    return {"status": "ok", "service": "Sales Aggregator API", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("sales_aggregator.main:app", host="0.0.0.0", port=8000, reload=True)
