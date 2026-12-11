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
                    campaigns = transform_campaigns(page)
                    with engine.begin() as connection:
                        AdvertisingCampaignRepository(connection).upsert(campaigns)
                    campaigns_count += len(campaigns)
                    for ad_page in client.get_ads([campaign.id for campaign in campaigns], page_size):
                        ads = transform_ads(ad_page)
                        with engine.begin() as connection:
                            AdvertisementRepository(connection).upsert(ads)
                        ads_count += len(ads)

                for page in extract_statistics(client, date_from, date_to, page_size):
                    statistics = transform_statistics(page)
                    with engine.begin() as connection:
                        AdvertisementDailyStatisticsRepository(connection).upsert(statistics)
                    statistics_count += len(statistics)

        result = ETLResultDTO(campaigns=campaigns_count, ads=ads_count, statistics=statistics_count)
        logger.info("ETL completed for %s to %s: %s", date_from, date_to, result.model_dump())
        return result

