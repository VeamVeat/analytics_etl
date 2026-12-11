import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, Mock, call, patch

from direct_etl.dto import ETLResultDTO
from direct_etl.services.pipeline import YandexDirectETLPipeline
from direct_etl.services.extract import extract_statistics
from direct_etl.services.transform import transform_statistics


class PipelineComponentsTest(unittest.TestCase):
    def test_saves_campaign_pages_before_ad_pages(self):
        config = Mock()
        config.etl.batch_size = 1
        client = MagicMock()
        client.__enter__.return_value = client
        campaign = {"Id": 1, "Name": "Test", "State": "ON", "Status": "ACCEPTED"}
        ad = {"Id": 2, "CampaignId": 1, "AdGroupId": 3, "Type": "TEXT_AD", "State": "ON", "Status": "ACCEPTED"}
        client.get_campaigns.return_value = [[campaign], [campaign]]
        client.get_ads.side_effect = [[[ad]], []]
        client.get_report.return_value = []
        calls = []
        with (
            patch("direct_etl.services.pipeline.YandexDirectClient", return_value=client),
            patch("direct_etl.services.pipeline.DBConnection", return_value=MagicMock()),
            patch("direct_etl.services.pipeline.AdvertisingCampaignRepository") as campaign_repo,
            patch("direct_etl.services.pipeline.AdvertisementRepository") as ad_repo,
        ):
            campaign_repo.return_value.upsert.side_effect = lambda _: calls.append("campaign")
            ad_repo.return_value.upsert.side_effect = lambda _: calls.append("ad")
            result = YandexDirectETLPipeline(config).run(date(2026, 12, 1), date(2026, 12, 1))
        self.assertEqual(calls, ["campaign", "ad", "campaign"])
        self.assertEqual((result.campaigns, result.ads), (2, 1))

    def test_saves_each_report_page_separately(self):
        config = Mock()
        config.etl.batch_size = 2
        client = MagicMock()
        client.__enter__.return_value = client
        client.get_campaigns.return_value = [[{"Id": 1, "Name": "Test", "State": "ON", "Status": "ACCEPTED"}]]
        client.get_ads.return_value = []
        row = {"Date": "2026-12-01", "AdId": "1", "Impressions": "10", "Clicks": "2", "Cost": "1000000"}
        client.get_report.side_effect = [[row, row], [row]]
        database = MagicMock()
        engine = database.__enter__.return_value
        with (
            patch("direct_etl.services.pipeline.YandexDirectClient", return_value=client),
            patch("direct_etl.services.pipeline.DBConnection", return_value=database),
            patch("direct_etl.services.pipeline.AdvertisingCampaignRepository"),
            patch("direct_etl.services.pipeline.AdvertisementRepository"),
            patch("direct_etl.services.pipeline.AdvertisementDailyStatisticsRepository") as stats_repo,
        ):
            result = YandexDirectETLPipeline(config).run(date(2026, 12, 1), date(2026, 12, 1))
        self.assertEqual(result, ETLResultDTO(campaigns=1, ads=0, statistics=3))
        self.assertEqual(engine.begin.call_count, 3)
        self.assertEqual([len(c.args[0]) for c in stats_repo.return_value.upsert.call_args_list], [2, 1])
        self.assertEqual(client.get_report.call_args_list, [
            call(date(2026, 12, 1), date(2026, 12, 1), 0, 2),
            call(date(2026, 12, 1), date(2026, 12, 1), 2, 2),
        ])

    def test_report_ranges_are_inclusive_and_nonoverlapping(self):
        client = Mock()
        client.get_report.return_value = []
        self.assertEqual(list(extract_statistics(client, date(2026, 1, 1), date(2026, 4, 1))), [])
        self.assertEqual(client.get_report.call_args_list, [
            call(date(2026, 1, 1), date(2026, 3, 31), 0, 1000),
            call(date(2026, 4, 1), date(2026, 4, 1), 0, 1000),
        ])

    def test_money_is_converted_from_micros(self):
        result = transform_statistics([{"Date": "2026-12-01", "AdId": "1", "Impressions": "10", "Clicks": "2", "Cost": "1234567"}])
        self.assertEqual(result[0].cost, Decimal("1.234567"))
