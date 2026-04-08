"""Сервис хранения данных продаж (in-memory)."""

import threading
from datetime import date
from typing import Optional

from sales_aggregator.models.sale import MarketplaceEnum, SaleCreate, StatusEnum


def _parse_date(value: str | date) -> date:
    """Привести значение к date."""
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)


class SalesStorage:
    """Потокобезопасное in-memory хранилище продаж."""

    def __init__(self) -> None:
        self._sales: list[dict] = []
        self._lock = threading.Lock()

    def add_sales(self, sales: list[SaleCreate]) -> int:
        """Добавить список продаж. Возвращает количество добавленных."""
        with self._lock:
            for sale in sales:
                self._sales.append(sale.model_dump(mode="json"))
            return len(sales)

    def get_sales(
        self,
        marketplace: Optional[MarketplaceEnum] = None,
        status: Optional[StatusEnum] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
    ) -> list[dict]:
        """Получить продажи с фильтрацией."""
        with self._lock:
            result = self._sales.copy()

        if marketplace is not None:
            result = [s for s in result if s["marketplace"] == marketplace.value]
        if status is not None:
            result = [s for s in result if s["status"] == status.value]
        if date_from is not None:
            result = [s for s in result if _parse_date(s["sold_at"]) >= date_from]
        if date_to is not None:
            result = [s for s in result if _parse_date(s["sold_at"]) <= date_to]

        return result

    def get_all(self) -> list[dict]:
        """Получить все продажи."""
        with self._lock:
            return self._sales.copy()

    def clear(self) -> None:
        """Очистить хранилище (для тестов)."""
        with self._lock:
            self._sales.clear()


# Глобальный экземпляр хранилища
storage = SalesStorage()
