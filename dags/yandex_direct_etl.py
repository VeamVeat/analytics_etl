import os
from datetime import timedelta

import pendulum
from airflow.sdk import DAG

from dags_internals.operators.yandex_direct_etl_operator import YandexDirectETLOperator


default_args = {
    "owner": "airflow",
    "retries": int(os.getenv("ETL_RETRIES", "2")),
    "retry_delay": timedelta(seconds=int(os.getenv("ETL_RETRY_DELAY_SECONDS", "300"))),
}


with DAG(
    dag_id="yandex_direct_etl",
    default_args=default_args,
    description="Загрузка данных Яндекс Директа в PostgreSQL",
    schedule=os.getenv("ETL_SCHEDULE", "0 3 * * *"),
    start_date=pendulum.datetime(2025, 1, 1, tz=os.getenv("APP_TIMEZONE", "Europe/Moscow")),
    catchup=False,
    max_active_runs=int(os.getenv("ETL_MAX_ACTIVE_RUNS", "1")),
    tags=["etl", "yandex_direct"],
) as dag:
    YandexDirectETLOperator(task_id="load_advertising_data")
