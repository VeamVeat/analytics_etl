from __future__ import annotations

from datetime import date as Date
from decimal import Decimal

from pydantic import BaseModel, Field


class AdvertisingCampaignDTO(BaseModel):
    id: int
    name: str
    state: str
    status: str


class AdvertisementDTO(BaseModel):
    id: int
    campaign_id: int
    ad_group_id: int
    type: str
    state: str
    status: str


class AdvertisementDailyStatisticsDTO(BaseModel):
    date: Date
    ad_id: int
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    cost: Decimal = Field(ge=0)


class ETLResultDTO(BaseModel):
    campaigns: int = Field(ge=0)
    ads: int = Field(ge=0)
    statistics: int = Field(ge=0)
