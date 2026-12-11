FROM apache/airflow:3.1.7-python3.12

USER root
RUN mkdir -p /opt/etl /opt/airflow/shared && chown airflow:root /opt/etl /opt/airflow/shared
USER airflow

WORKDIR /opt/etl

ENV PATH="/home/airflow/.local/bin:$PATH" \
    UV_PROJECT_ENVIRONMENT=/opt/etl/.venv \
    PYTHONPATH=/opt/etl/src \
    PYTHONUNBUFFERED=1

RUN python -m pip install --no-cache-dir uv==0.12.12

COPY --chown=airflow:root pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --python /usr/local/bin/python

COPY --chown=airflow:root src ./src
COPY --chown=airflow:root alembic.ini ./
COPY --chown=airflow:root db ./db
COPY --chown=airflow:root dags /opt/airflow/dags
