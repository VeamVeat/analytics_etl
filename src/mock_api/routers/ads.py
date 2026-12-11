from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from mock_api.dependencies import verify_token
from mock_api.schemas import AdvertisementResponse, GetRequest
from mock_api.services.ads import AdvertisementService

router = APIRouter(prefix="/json/v5", tags=["Ads"], dependencies=[Depends(verify_token)])


@router.post("/ads", response_model=AdvertisementResponse, response_model_exclude_none=True)
def get_ads(request: GetRequest, service: Annotated[AdvertisementService, Depends()]) -> AdvertisementResponse:
    unsupported = set(request.params.FieldNames) - {"Id", "CampaignId", "AdGroupId", "Type", "State", "Status"}

    if unsupported:
        raise HTTPException(status_code=400, detail=f"Unsupported fields: {', '.join(sorted(unsupported))}")

    criteria = request.params.SelectionCriteria

    for name, limit in (("Ids", 10000), ("AdGroupIds", 1000), ("CampaignIds", 10)):
        values = getattr(criteria, name)

        if values is not None and not 1 <= len(values) <= limit:
            raise HTTPException(status_code=400, detail=f"{name} must contain between 1 and {limit} IDs")

    if not any((criteria.Ids, criteria.AdGroupIds, criteria.CampaignIds)):
        raise HTTPException(status_code=400, detail="Ads selection requires IDs")

    return service.get_ads(request.params)
