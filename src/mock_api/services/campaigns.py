from mock_api.generator import load_campaigns
from mock_api.schemas import (
    CampaignResponse,
    CampaignResult,
    GetParams,
    SelectionCriteria,
)
from mock_api.utils import paginate, select_fields


class CampaignService:
    def get_campaigns(
        self,
        params: GetParams,
    ) -> CampaignResponse:
        campaigns = load_campaigns()

        campaigns = self._filter_campaigns(campaigns, params.SelectionCriteria)
        campaigns, limited_by = paginate(campaigns, params.Page)
        campaigns = select_fields(campaigns, params.FieldNames)

        return CampaignResponse(result=CampaignResult(Campaigns=campaigns, LimitedBy=limited_by))

    @staticmethod
    def _filter_campaigns(
        campaigns: list[dict],
        criteria: SelectionCriteria,
    ) -> list[dict]:
        if criteria.Ids is None:
            return campaigns

        ids = set(criteria.Ids)

        return [
            campaign
            for campaign in campaigns
            if campaign["Id"] in ids
        ]

