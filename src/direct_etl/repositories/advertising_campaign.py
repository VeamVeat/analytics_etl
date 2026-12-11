from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Connection

from direct_etl.dto import AdvertisingCampaignDTO
from direct_etl.models import AdvertisingCampaign


class AdvertisingCampaignRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def upsert(self, campaigns: list[AdvertisingCampaignDTO]) -> int:
        if not campaigns:
            return 0

        statement = insert(AdvertisingCampaign.__table__)

        statement = statement.on_conflict_do_update(
            index_elements=["id"],
            set_={
                "name": statement.excluded.name,
                "state": statement.excluded.state,
                "status": statement.excluded.status,
                "updated_at": func.now(),
            },
        )

        self._connection.execute(
            statement,
            [campaign.model_dump() for campaign in campaigns],
        )

        return len(campaigns)
