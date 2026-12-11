# Проверка чистого запуска и повторной загрузки

11 декабря 2026 года архив проекта распакован в отдельный каталог. Docker Compose запущен с новыми volumes и отключёнными внешними портами. DAG `yandex_direct_etl` включён; результаты `airflow dags list-runs`:

| Тип | Run ID (UTC) | Статус |
| --- | --- | --- |
| По расписанию | `scheduled__2026-12-10T00:00:00+00:00` | success |
| Вручную | `manual__2026-12-11T07:57:01.901781+00:00` | success |
| Повторно вручную | `manual__2026-12-11T07:57:31.779683+00:00` | success |

Оба ручных запуска выполнены за период 2026-12-01 — 2026-12-03 включительно. До повторного запуска одна строка временно изменена: `cost` объявления `10101` за 2026-12-01 увеличен на 1. После повторной загрузки значение восстановилось с `581.848254` до `580.848254`.

SQL-сверка строк статистики до изменения и после повторного запуска дала одинаковый результат. Хеш рассчитан по отсортированным `date`, `ad_id`, `impressions`, `clicks`, `cost`; служебное поле `loaded_at` не включено.

```sql
SELECT count(*) AS rows,
       count(DISTINCT (date, ad_id)) AS unique_keys,
       md5(string_agg(format('%s|%s|%s|%s|%s', date, ad_id, impressions, clicks, cost), ';' ORDER BY date, ad_id)) AS values_hash
FROM ad_daily_stats
WHERE date BETWEEN DATE '2026-12-01' AND DATE '2026-12-03';
```

```text
rows | unique_keys | values_hash
150  | 150         | 560b37c031dcdfca5c23d29f7b8b8e82
```

Проверка выполнена с локальным Mock API. Все данные тестовые.
