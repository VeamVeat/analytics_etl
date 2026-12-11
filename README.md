# Загрузка данных Яндекс Директа

Проект запускает ETL в Airflow и сохраняет кампании, объявления и дневную статистику в PostgreSQL. Для демонстрации используется локальный Mock API с тестовыми данными.

## Запуск

Нужны Linux-сервер с установленными Docker Engine и Docker Compose plugin, доступ в интернет и 4 ГБ RAM.

```sh
git clone https://github.com/VeamVeat/analytics_etl.git /opt/analytics-etl
cd /opt/analytics-etl
cp .env.example .env
docker compose up -d --build
docker compose ps
```

Включите DAG `yandex_direct_etl` в Airflow. По умолчанию он запускается ежедневно в 03:00 (`Europe/Moscow`). Обычный запуск доступен только на сервере. Чтобы открыть интерфейсы с других устройств, выполните вместо команды запуска:

```sh
docker compose -f docker-compose.yaml -f docker-compose.server.yaml up -d --build
```

Разрешите входящие TCP-порты `8080` и `8000` в firewall. Airflow: `http://АДРЕС_СЕРВЕРА:8080`, Swagger Mock API: `http://АДРЕС_СЕРВЕРА:8000/docs`. Это временный показ без HTTPS; не оставляйте интерфейсы доступными публично.

## Загрузка и просмотр результата

Для исторического периода в Airflow нажмите **Trigger DAG** и укажите даты (обе включаются):

```json
{"date_from": "2026-12-01", "date_to": "2026-12-03"}
```

Дождитесь статуса `success`. Результат можно посмотреть в PostgreSQL:

```sh
docker compose exec postgres psql -U analytics -d analytics -c \
  "SELECT date, ad_id, impressions, clicks, cost FROM ad_daily_stats ORDER BY date, ad_id LIMIT 20;"
```

Также доступны таблицы `campaigns` и `ads`. Проверить количество строк:

```sh
docker compose exec postgres psql -U analytics -d analytics -c \
  "SELECT (SELECT count(*) FROM campaigns) campaigns, (SELECT count(*) FROM ads) ads, (SELECT count(*) FROM ad_daily_stats) statistics;"
```

## Хранение данных

- `campaigns` — кампании, ключ `id`.
- `ads` — объявления, ключ `id`.
- `ad_daily_stats` — статистика по объявлению за день, ключ `(date, ad_id)`.

Страницы сохраняются отдельными транзакциями. Повторный запуск обновляет строки по ключам (UPSERT). Расход хранится с точностью до шести знаков после запятой.

В `artifacts/data/` приложены примеры CSV, в `artifacts/logs/` — лог и сверка успешного прогона: 5 кампаний, 50 объявлений, 150 строк статистики за три дня.

## Примечание об источнике

Сейчас данные поступают из Mock API, а не из Яндекс Директа. Песочница Яндекса недоступна с 15 июля 2026 года; поэтому реальный API в этом проекте не проверен.
