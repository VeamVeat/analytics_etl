import unittest
from datetime import date
from unittest.mock import patch

import httpx

from direct_etl.clients.yandex_direct import YandexDirectClient
from direct_etl.config import HTTPSettings


class ClientTest(unittest.TestCase):
    def setUp(self):
        self.settings = HTTPSettings('http://mock/json/v5', 'test', 30, 120)

    def test_pagination_fetches_all_pages(self):
        offsets = []

        def handle(request):
            import json
            offset = json.loads(request.content)['params']['Page']['Offset']
            offsets.append(offset)
            result = {'Campaigns': [{'Id': offset + 1}]}
            if offset == 0:
                result['LimitedBy'] = 1
            return httpx.Response(200, json={'result': result})

        transport = httpx.MockTransport(handle)
        with httpx.Client(base_url='http://mock/json/v5/', transport=transport) as http:
            with patch('direct_etl.clients.yandex_direct.httpx.Client', return_value=http):
                client = YandexDirectClient(self.settings)
                pages = client.get_campaigns()
                self.assertEqual(next(pages), [{'Id': 1}])
                self.assertEqual(offsets, [0])
                self.assertEqual(next(pages), [{'Id': 2}])
                self.assertEqual(list(pages), [])
        self.assertEqual(offsets, [0, 1])

    def test_ads_group_campaigns_and_reset_offset(self):
        import json
        requests = []

        def handle(request):
            params = json.loads(request.content)["params"]
            ids = params["SelectionCriteria"]["CampaignIds"]
            offset = params["Page"]["Offset"]
            requests.append((ids, offset))
            result = {"Ads": [{"Id": ids[0] * 100 + offset}]}
            if len(ids) == 10 and offset == 0:
                result["LimitedBy"] = 1
            return httpx.Response(200, json={"result": result})

        with httpx.Client(base_url="http://mock/json/v5/", transport=httpx.MockTransport(handle)) as http:
            with patch("direct_etl.clients.yandex_direct.httpx.Client", return_value=http):
                client = YandexDirectClient(self.settings)
                self.assertEqual(len(list(client.get_ads(list(range(1, 12))))), 3)
                self.assertEqual(list(client.get_ads([])), [])
        self.assertEqual(requests, [(list(range(1, 11)), 0), (list(range(1, 11)), 1), ([11], 0)])

    @patch('direct_etl.clients.yandex_direct.time.sleep')
    def test_report_waits_until_ready(self, sleep):
        statuses = iter([201, 202, 200])

        def handle(request):
            import json
            self.assertNotIn('returnMoneyInMicros', request.headers)
            self.assertNotIn('IncludeDiscount', json.loads(request.content)['params'])
            status = next(statuses)
            return httpx.Response(status, headers={'retryIn': '1'}, text='Date\tAdId\tImpressions\tClicks\tCost\n2026-12-01\t1\t10\t2\t1000000\n' if status == 200 else '')

        transport = httpx.MockTransport(handle)
        with httpx.Client(base_url='http://mock/json/v5/', transport=transport) as http:
            with patch('direct_etl.clients.yandex_direct.httpx.Client', return_value=http):
                client = YandexDirectClient(self.settings)
                report = client.get_report(date(2026, 12, 1), date(2026, 12, 1))
        self.assertEqual(report[0]['Cost'], '1000000')
        self.assertEqual(sleep.call_count, 2)
