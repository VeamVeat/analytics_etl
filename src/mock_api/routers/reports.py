from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response

from mock_api.dependencies import verify_token
from mock_api.schemas import ReportRequest
from mock_api.services.reports import ReportService


router = APIRouter(
    prefix="/json/v5",
    tags=["Reports"],
    dependencies=[Depends(verify_token)],
)


@router.post("/reports")
def get_report(
    request: ReportRequest,
    service: Annotated[ReportService, Depends()],
    skip_header: Annotated[str | None, Header(alias="skipReportHeader")] = None,
    skip_summary: Annotated[str | None, Header(alias="skipReportSummary")] = None,
) -> Response:
    try:
        report = service.get_report(request.params, skip_header == "true", skip_summary == "true")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if report is None:
        return Response(status_code=201, headers={"retryIn": "1"})

    return Response(content=report, media_type="text/tab-separated-values")
