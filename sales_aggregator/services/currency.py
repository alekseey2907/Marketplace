"""Сервис получения курсов валют с кэшированием."""

import logging
import time
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

CBR_API_URL = "https://www.cbr-xml-daily.ru/daily_json.js"
CACHE_TTL_SECONDS = 3600  # 1 час


class CurrencyService:
    """Получение и кэширование курса USD из API ЦБ РФ."""

    def __init__(self) -> None:
        self._cached_rate: Optional[float] = None
        self._cached_at: float = 0.0

    async def get_usd_rate(self) -> float:
        """
        Получить курс USD/RUB.

        Возвращает кэшированное значение, если кэш ещё актуален.
        Поднимает RuntimeError, если API недоступен.
        """
        now = time.time()
        if self._cached_rate is not None and (now - self._cached_at) < CACHE_TTL_SECONDS:
            logger.info("Используем кэшированный курс USD: %.4f", self._cached_rate)
            return self._cached_rate

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(CBR_API_URL)
                response.raise_for_status()
                data = response.json()

            usd_rate = float(data["Valute"]["USD"]["Value"])
            self._cached_rate = usd_rate
            self._cached_at = now
            logger.info("Курс USD обновлён: %.4f", usd_rate)
            return usd_rate

        except Exception as exc:
            logger.error("Ошибка при получении курса валют: %s", exc)
            # Если есть устаревший кэш — используем его как fallback
            if self._cached_rate is not None:
                logger.warning("Используем устаревший кэш курса: %.4f", self._cached_rate)
                return self._cached_rate
            raise RuntimeError("API курсов валют ЦБ РФ недоступен") from exc

    def invalidate_cache(self) -> None:
        """Сбросить кэш (для тестов)."""
        self._cached_rate = None
        self._cached_at = 0.0


# Глобальный экземпляр
currency_service = CurrencyService()
