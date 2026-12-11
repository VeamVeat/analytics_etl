FROM python:3.12.9-slim

WORKDIR /app

ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1

RUN python -m pip install --no-cache-dir uv==0.12.12

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY src/mock_api ./src/mock_api

CMD ["python", "-m", "mock_api.main"]
