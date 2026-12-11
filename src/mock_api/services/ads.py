from mock_api.generator import load_ads
from mock_api.schemas import (
    AdvertisementResponse,
    AdvertisementResult,
    GetParams,
    SelectionCriteria,
)
from mock_api.utils import paginate, select_fields


class AdvertisementService:
    def get_ads(
        self,
        params: GetParams,
    ) -> AdvertisementResponse:
        ads = load_ads()

        ads = self._filter_ads(ads, params.SelectionCriteria)
        ads, limited_by = paginate(ads, params.Page)
        ads = select_fields(ads, params.FieldNames)

        return AdvertisementResponse(result=AdvertisementResult(Ads=ads, LimitedBy=limited_by))

    @staticmethod
    def _filter_ads(
        ads: list[dict],
        criteria: SelectionCriteria,
    ) -> list[dict]:
        ids = set(criteria.Ids) if criteria.Ids is not None else None
        campaign_ids = set(criteria.CampaignIds) if criteria.CampaignIds is not None else None
        group_ids = set(criteria.AdGroupIds) if criteria.AdGroupIds is not None else None

        return [
            ad
            for ad in ads
            if (ids is None or ad["Id"] in ids)
            and (group_ids is None or ad["AdGroupId"] in group_ids)
            and (
                campaign_ids is None
                or ad["CampaignId"] in campaign_ids
            )
        ]

