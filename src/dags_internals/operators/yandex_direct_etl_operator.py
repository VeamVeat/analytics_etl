import os
import subprocess
from datetime import date, timedelta
from typing import Any

from airflow.sdk import BaseOperator


class YandexDirectETLOperator(BaseOperator):
    def execute(self, context: dict[str, Any]) -> None:
        params = context["dag_run"].conf or {}
        date_from = params.get("date_from")
        date_to = params.get("date_to")

        if date_from is not None or date_to is not None:
            if not isinstance(date_from, str) or not isinstance(date_to, str):
                raise ValueError("Both date_from and date_to must be YYYY-MM-DD strings")

            start = date.fromisoformat(date_from)
            end = date.fromisoformat(date_to)

            if start > end:
                raise ValueError("date_from must not be later than date_to")
        else:
            if getattr(context["dag_run"], "run_type", None) == "manual":
                raise ValueError("Manual runs must provide date_from and date_to")
            timezone = os.getenv("APP_TIMEZONE", "Europe/Moscow")
            interval_start = context.get("data_interval_start")
            interval_end = context.get("data_interval_end")
            if interval_start is None or interval_end is None:
                raise ValueError("Manual runs must provide date_from and date_to")
            interval_start = interval_start.in_timezone(timezone)
            interval_end = interval_end.in_timezone(timezone)
            if interval_start.time() != interval_end.time():
                raise ValueError("Scheduled intervals must span whole local calendar days")
            start = interval_start.date()
            end = interval_end.date() - timedelta(days=1)
            if start > end:
                raise ValueError("Scheduled interval must contain at least one full day")

        subprocess.run(
            ["/opt/etl/.venv/bin/python", "-m", "direct_etl.main", start.isoformat(), end.isoformat()],
            check=True,
        )
