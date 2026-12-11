from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class SelectionCriteria(BaseModel):
    Ids: list[int] | None = None
    CampaignIds: list[int] | None = None
    AdGroupIds: list[int] | None = None


class Page(BaseModel):
    Limit: int = Field(default=1000, ge=1, le=10000)
    Offset: int = Field(default=0, ge=0)


PageType = Page


class GetParams(BaseModel):
    SelectionCriteria: SelectionCriteria
    FieldNames: list[str]
    Page: PageType | None = None


class GetRequest(BaseModel):
    method: Literal["get"]
    params: GetParams


class ReportSelectionCriteria(BaseModel):
    DateFrom: date
    DateTo: date


class ReportOrder(BaseModel):
    Field: Literal["Date", "CampaignId", "AdId", "Impressions", "Clicks", "Cost"]
    SortOrder: Literal["ASCENDING", "DESCENDING"] = "ASCENDING"


class ReportParams(BaseModel):
    SelectionCriteria: ReportSelectionCriteria
    FieldNames: list[str]
    ReportName: str
    ReportType: Literal["AD_PERFORMANCE_REPORT"]
    DateRangeType: Literal["CUSTOM_DATE"]
    Format: Literal["TSV"]
    IncludeVAT: Literal["YES", "NO"]
    IncludeDiscount: Literal["YES", "NO"] | None = None
    Page: PageType | None = None
    OrderBy: list[ReportOrder] | None = None


class ReportRequest(BaseModel):
    params: ReportParams


class CampaignResult(BaseModel):
    Campaigns: list[dict]
    LimitedBy: int | None = None


class CampaignResponse(BaseModel):
    result: CampaignResult


class AdvertisementResult(BaseModel):
    Ads: list[dict]
    LimitedBy: int | None = None


class AdvertisementResponse(BaseModel):
    result: AdvertisementResult
