# Sales Aggregator API

REST API для загрузки, хранения и агрегации данных о продажах с маркетплейсов.

## Возможности

- **POST /sales** — добавление одной или нескольких продаж (batch)
- **GET /sales** — получение списка продаж с фильтрацией и пагинацией
- **GET /analytics/summary** — агрегированные метрики за период (с группировкой)
- **GET /analytics/top-products** — топ продуктов за период
- **GET /analytics/summary-usd** — метрики в USD по курсу ЦБ РФ
- **POST /analytics/upload-csv** — загрузка продаж из CSV-файла

## Установка и запуск

### Локально

```bash
# Установить зависимости
cd sales_aggregator
pip install -r requirements.txt

# Запустить сервер
uvicorn sales_aggregator.main:app --reload
```

Сервер будет доступен по адресу: http://localhost:8000

### Docker

```bash
# Собрать образ
docker build -t sales-aggregator .

# Запустить контейнер
docker run -p 8000:8000 sales-aggregator
```

## Документация API

После запуска сервиса:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Примеры использования

### Добавить продажи

```bash
curl -X POST http://localhost:8000/sales \
  -H "Content-Type: application/json" \
  -d '[
    {
      "order_id": "ORD-001",
      "marketplace": "ozon",
      "product_name": "Кабель USB-C",
      "quantity": 3,
      "price": 450.00,
      "cost_price": 120.00,
      "status": "delivered",
      "sold_at": "2025-03-15"
    }
  ]'
```

### Получить продажи с фильтрацией

```bash
curl "http://localhost:8000/sales?marketplace=ozon&status=delivered&page=1&page_size=10"
```

### Аналитика за период

```bash
curl "http://localhost:8000/analytics/summary?date_from=2025-03-01&date_to=2025-03-31&group_by=marketplace"
```

### Топ продуктов

```bash
curl "http://localhost:8000/analytics/top-products?date_from=2025-03-01&date_to=2025-03-31&sort_by=revenue&limit=5"
```

### Загрузка CSV

```bash
curl -X POST http://localhost:8000/analytics/upload-csv \
  -F "file=@sample_data.csv"
```

## Тесты

```bash
cd sales_aggregator
pytest tests/ -v
```

## Структура проекта

```
sales_aggregator/
├── main.py              # Точка входа FastAPI
├── models/
│   ├── sale.py          # Pydantic-модели продаж
│   └── analytics.py     # Модели ответов аналитики
├── routers/
│   ├── sales.py         # CRUD эндпоинты
│   └── analytics.py     # Аналитические эндпоинты
├── services/
│   ├── storage.py       # In-memory хранение данных
│   ├── aggregation.py   # Логика агрегации (Pandas)
│   └── currency.py      # Работа с API курсов валют ЦБ РФ
├── tests/
│   ├── conftest.py      # Фикстуры для тестов
│   └── test_api.py      # Тесты API
├── requirements.txt
├── Dockerfile
└── README.md
```
