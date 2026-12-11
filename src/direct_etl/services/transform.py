from decimal import Decimal

from direct_etl.dto import AdvertisementDailyStatisticsDTO, AdvertisementDTO, AdvertisingCampaignDTO

MICROS_PER_UNIT = Decimal(1_000_000)


def transform_campaigns(items: list[dict]) -> list[AdvertisingCampaignDTO]:
    return [
        AdvertisingCampaignDTO(
            id=item["Id"],
            name=item["Name"],
            state=item["State"],
            status=item["Status"],
        )
        for item in items
    ]


def transform_ads(items: list[dict]) -> list[AdvertisementDTO]:
    return [
        AdvertisementDTO(
            id=item["Id"],
            campaign_id=item["CampaignId"],
            ad_group_id=item["AdGroupId"],
            type=item["Type"],
            state=item["State"],
            status=item["Status"],
        )
        for item in items
    ]


def transform_statistics(items: list[dict]) -> list[AdvertisementDailyStatisticsDTO]:
    return [
        AdvertisementDailyStatisticsDTO(
            date=item["Date"],
            ad_id=item["AdId"],
            impressions=item["Impressions"],
            clicks=item["Clicks"],
            cost=Decimal(item["Cost"]) / MICROS_PER_UNIT,
        )
        for item in items
    ]

