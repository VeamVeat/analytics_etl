from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Connection

from direct_etl.dto import AdvertisementDTO
from direct_etl.models import Advertisement


class AdvertisementRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def upsert(self, ads: list[AdvertisementDTO]) -> int:
        if not ads:
            return 0

        statement = insert(Advertisement.__table__)

        statement = statement.on_conflict_do_update(
            index_elements=["id"],
            set_={
                "campaign_id": statement.excluded.campaign_id,
                "ad_group_id": statement.excluded.ad_group_id,
                "type": statement.excluded.type,
                "state": statement.excluded.state,
                "status": statement.excluded.status,
                "updated_at": func.now(),
            },
        )

        self._connection.execute(
            statement,
            [ad.model_dump() for ad in ads],
        )

        return len(ads)
