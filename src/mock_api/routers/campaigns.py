from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from mock_api.dependencies import verify_token
from mock_api.schemas import CampaignResponse, GetRequest
from mock_api.services.campaigns import CampaignService


router = APIRouter(
    prefix="/json/v5",
    tags=["Campaigns"],
    dependencies=[Depends(verify_token)],
)


@router.post(
    "/campaigns",
    response_model=CampaignResponse,
    response_model_exclude_none=True,
)
def get_campaigns(
    request: GetRequest,
    service: Annotated[CampaignService, Depends()],
) -> CampaignResponse:
    unsupported = set(request.params.FieldNames) - {"Id", "Name", "State", "Status"}

    if unsupported:
        raise HTTPException(status_code=400, detail=f"Unsupported fields: {', '.join(sorted(unsupported))}")

    return service.get_campaigns(request.params)
