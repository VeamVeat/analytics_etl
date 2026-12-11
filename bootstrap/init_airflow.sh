#!/bin/sh
set -eu

python - <<'PY'
import os

import psycopg2
from psycopg2 import sql

database = os.getenv("AIRFLOW_DB_NAME", "airflow")
connection = psycopg2.connect(
    host="postgres",
    dbname=os.environ["POSTGRES_DB"],
    user=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
)
connection.autocommit = True
try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database,))
        if cursor.fetchone() is None:
            cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
finally:
    connection.close()
PY

exec airflow db migrate
