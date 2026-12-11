import csv
import io
from datetime import date
from threading import Lock

from mock_api.generator import generate_statistics
from mock_api.schemas import ReportParams


SUPPORTED_FIELDS = {
    "Date",
    "CampaignId",
    "AdId",
    "Impressions",
    "Clicks",
    "Cost",
}
MAX_REPORT_DAYS = 90
pending_reports: set[str] = set()
reports_lock = Lock()


class ReportService:
    def get_report(self, params: ReportParams, skip_header: bool = False, skip_summary: bool = False) -> str | None:
        criteria = params.SelectionCriteria
        self._validate_period(criteria.DateFrom, criteria.DateTo)
        self._validate_fields(params.FieldNames)
        if self._enqueue(params):
            return None
        statistics = generate_statistics(criteria.DateFrom, criteria.DateTo)
        if params.OrderBy:
            for order in reversed(params.OrderBy):
                statistics.sort(key=lambda row: row[order.Field], reverse=order.SortOrder == "DESCENDING")
        if params.Page is not None:
            start = params.Page.Offset
            statistics = statistics[start:start + params.Page.Limit]
        report = self._to_tsv(statistics, params.FieldNames)
        if not skip_header:
            report = f"{params.ReportName} ({criteria.DateFrom} - {criteria.DateTo})\n" + report
        if not skip_summary:
            report += f"Total rows: {len(statistics)}\n"
        return report

    @staticmethod
    def _enqueue(params: ReportParams) -> bool:
        key = params.model_dump_json()
        with reports_lock:
            if key in pending_reports:
                pending_reports.remove(key)
                return False
            pending_reports.add(key)
            return True

    @staticmethod
    def _validate_period(date_from: date, date_to: date) -> None:
        if date_from > date_to:
            raise ValueError("DateFrom must not be later than DateTo")
        if (date_to - date_from).days + 1 > MAX_REPORT_DAYS:
            raise ValueError(f"Report period must not exceed {MAX_REPORT_DAYS} days")

    @staticmethod
    def _validate_fields(field_names: list[str]) -> None:
        if not field_names:
            raise ValueError("FieldNames must not be empty")
        unsupported = set(field_names) - SUPPORTED_FIELDS
        if unsupported:
            raise ValueError(f"Unsupported report fields: {', '.join(sorted(unsupported))}")

    @staticmethod
    def _to_tsv(statistics: list[dict], field_names: list[str]) -> str:
        output = io.StringIO(newline="")
        writer = csv.DictWriter(
            output,
            fieldnames=field_names,
            delimiter="\t",
            lineterminator="\n",
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(statistics)
        return output.getvalue()
