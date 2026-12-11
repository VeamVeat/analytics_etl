import logging
from datetime import date

from direct_etl.clients.yandex_direct import YandexDirectClient
from direct_etl.config import Config
from direct_etl.db import DBConnection
from direct_etl.dto import ETLResultDTO
from direct_etl.repositories.advertisement import AdvertisementRepository
from direct_etl.repositories.advertisement_daily_statistics import AdvertisementDailyStatisticsRepository
from direct_etl.repositories.advertising_campaign import AdvertisingCampaignRepository
from direct_etl.services.extract import extract_statistics
from direct_etl.services.transform import transform_ads, transform_campaigns, transform_statistics

logger = logging.getLogger(__name__)


class YandexDirectETLPipeline:
    def __init__(self, config: Config) -> None:
        self.config = config

    @staticmethod
    def _save_campaign_page(engine, page: list[dict]) -> list:
        campaigns = transform_campaigns(page)
        with engine.begin() as connection:
            AdvertisingCampaignRepository(connection).upsert(campaigns)
        return campaigns

    @staticmethod
    def _save_ad_pages(engine, client: YandexDirectClient, campaign_ids: list[int], page_size: int) -> int:
        ads_count = 0
        for page in client.get_ads(campaign_ids, page_size):
            ads = transform_ads(page)
            with engine.begin() as connection:
                AdvertisementRepository(connection).upsert(ads)
            ads_count += len(ads)
        return ads_count

    @staticmethod
    def _save_statistics_pages(engine, client: YandexDirectClient, date_from: date, date_to: date, page_size: int) -> int:
        statistics_count = 0
        for page in extract_statistics(client, date_from, date_to, page_size):
            statistics = transform_statistics(page)
            with engine.begin() as connection:
                AdvertisementDailyStatisticsRepository(connection).upsert(statistics)
            statistics_count += len(statistics)
        return statistics_count

    def run(self, date_from: date, date_to: date) -> ETLResultDTO:
        if date_from > date_to:
            raise ValueError("Start date must not be later than end date")

        if self.config.etl.batch_size <= 0:
            raise ValueError("ETL_BATCH_SIZE must be positive")

        campaigns_count = 0
        ads_count = 0
        statistics_count = 0
        page_size = min(self.config.etl.batch_size, 1000)

        with YandexDirectClient(self.config.direct_api) as client:
            with DBConnection(self.config.database.url) as engine:
                for page in client.get_campaigns(page_size):
                    campaigns = self._save_campaign_page(engine, page)
                    campaigns_count += len(campaigns)
                    campaign_ids = [campaign.id for campaign in campaigns]
                    ads_count += self._save_ad_pages(engine, client, campaign_ids, page_size)

                statistics_count = self._save_statistics_pages(engine, client, date_from, date_to, page_size)

        result = ETLResultDTO(campaigns=campaigns_count, ads=ads_count, statistics=statistics_count)
        logger.info("ETL completed for %s to %s: %s", date_from, date_to, result.model_dump())
        return result
