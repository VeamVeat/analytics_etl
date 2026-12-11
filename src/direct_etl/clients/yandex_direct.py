import csv
import io
import time
from collections.abc import Iterator
from datetime import date
from itertools import batched
from types import TracebackType
from typing import Self

import httpx

from direct_etl.config import HTTPSettings


class YandexDirectClient:
    def __init__(self, settings: HTTPSettings) -> None:
        self.settings = settings
        self.client = httpx.Client(
            base_url=settings.url.rstrip("/") + "/",
            headers={"Authorization": f"Bearer {settings.token}", "Accept-Language": "en"},
            timeout=settings.timeout,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: type[BaseException] | None, exc_value: BaseException | None, traceback: TracebackType | None) -> None:
        self.client.close()

    def _get_pages(self, service: str, key: str, fields: list[str], page_size: int, criteria: dict | None = None) -> Iterator[list[dict]]:
        offset = 0

        while True:
            request = {
                "method": "get",
                "params": {
                    "SelectionCriteria": criteria or {},
                    "FieldNames": fields,
                    "Page": {"Limit": page_size, "Offset": offset},
                },
            }
            response = self.client.post(service, json=request)
            response.raise_for_status()
            data = response.json()
            if "error" in data:
                raise RuntimeError(f"Direct API error: {data['error']}")

            result = data["result"]
            yield result[key]
            next_offset = result.get("LimitedBy")
            if next_offset is None:
                return
            if next_offset <= offset:
                raise ValueError("API returned an invalid pagination offset")
            offset = next_offset

    def get_campaigns(self, page_size: int = 1000) -> Iterator[list[dict]]:
        return self._get_pages("campaigns", "Campaigns", ["Id", "Name", "State", "Status"], page_size)

    def get_ads(self, campaign_ids: list[int], page_size: int = 1000) -> Iterator[list[dict]]:
        for ids in batched(campaign_ids, 10):
            yield from self._get_pages(
                "ads", "Ads", ["Id", "CampaignId", "AdGroupId", "Type", "State", "Status"],
                page_size, {"CampaignIds": list(ids)},
            )

    def get_report(self, date_from: date, date_to: date, offset: int = 0, limit: int = 1000) -> list[dict]:
        fields = ["Date", "AdId", "Impressions", "Clicks", "Cost"]
        request = {
            "params": {
                "SelectionCriteria": {
                    "DateFrom": date_from.isoformat(),
                    "DateTo": date_to.isoformat(),
                },
                "FieldNames": fields,
                "Page": {"Limit": limit, "Offset": offset},
                "OrderBy": [{"Field": "Date"}, {"Field": "AdId"}],
                "ReportName": f"ads-{date_from}-{date_to}-{offset}-{limit}",
                "ReportType": "AD_PERFORMANCE_REPORT",
                "DateRangeType": "CUSTOM_DATE",
                "Format": "TSV",
                "IncludeVAT": "NO",
            },
        }
        headers = {
            "skipReportHeader": "true",
            "skipReportSummary": "true",
        }

        deadline = time.monotonic() + self.settings.report_timeout

        while True:
            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise TimeoutError("Report was not ready before the timeout")

            response = self.client.post("reports", json=request, headers=headers, timeout=min(self.settings.timeout, remaining))
            response.raise_for_status()

            if response.status_code == 200:
                reader = csv.DictReader(io.StringIO(response.text), delimiter="\t")

                if reader.fieldnames != fields:
                    raise ValueError(f"Unexpected report fields: {reader.fieldnames}")
                return list(reader)

            if response.status_code not in (201, 202):
                raise ValueError(f"Unexpected report status: {response.status_code}")

            delay = max(1, int(response.headers.get("retryIn", "1")))

            if time.monotonic() + delay >= deadline:
                raise TimeoutError("Report was not ready before the timeout")

            time.sleep(delay)
