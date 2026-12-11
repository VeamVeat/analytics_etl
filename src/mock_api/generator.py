import json
import random

from datetime import date, timedelta
from pathlib import Path


FIXTURES_PATH = Path(__file__).parent / "fixtures"


def load_campaigns() -> list[dict]:
    return json.loads(
        (FIXTURES_PATH / "campaigns.json").read_text(
            encoding="utf-8"
        )
    )


def load_ads() -> list[dict]:
    return json.loads(
        (FIXTURES_PATH / "ads.json").read_text(
            encoding="utf-8"
        )
    )


def generate_statistics(
    date_from: date,
    date_to: date,
) -> list[dict]:
    ads = load_ads()
    statistics = []

    current_date = date_from

    while current_date <= date_to:
        for ad in ads:
            generator = random.Random(
                f"{current_date.isoformat()}:{ad['Id']}"
            )

            impressions = generator.randint(100, 10000)
            clicks = generator.randint(0, impressions // 10)
            cost = clicks * generator.randint(
                5_000_000,
                50_000_000,
            )

            statistics.append({
                "Date": current_date.isoformat(),
                "CampaignId": ad["CampaignId"],
                "AdId": ad["Id"],
                "Impressions": impressions,
                "Clicks": clicks,
                "Cost": cost,
            })

        current_date += timedelta(days=1)

    return statistics
