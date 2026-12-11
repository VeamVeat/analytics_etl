from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Connection

from direct_etl.dto import AdvertisementDailyStatisticsDTO
from direct_etl.models import AdvertisementDailyStatistics


class AdvertisementDailyStatisticsRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def upsert(
        self,
        statistics: list[AdvertisementDailyStatisticsDTO],
    ) -> int:
        if not statistics:
            return 0

        statement = insert(AdvertisementDailyStatistics.__table__)

        statement = statement.on_conflict_do_update(
            index_elements=["date", "ad_id"],
            set_={
                "impressions": statement.excluded.impressions,
                "clicks": statement.excluded.clicks,
                "cost": statement.excluded.cost,
                "loaded_at": func.now(),
            },
        )

        self._connection.execute(
            statement,
            [item.model_dump() for item in statistics],
        )

        return len(statistics)
