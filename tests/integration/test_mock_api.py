import os
import unittest
from datetime import date
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from direct_etl.clients.yandex_direct import YandexDirectClient
from direct_etl.config import HTTPSettings
from direct_etl.services.extract import extract_statistics
from mock_api.main import app


class MockAPITest(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"MOCK_API_HOST": "0.0.0.0", "MOCK_API_PORT": "8000", "MOCK_API_TOKEN": "test", "LOG_LEVEL": "INFO"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.client = TestClient(app)
        self.headers = {"Authorization": "Bearer test"}

    def test_authorization_and_pagination(self):
        body = {"method": "get", "params": {"SelectionCriteria": {}, "FieldNames": ["Id"], "Page": {"Limit": 2, "Offset": 0}}}
        self.assertEqual(self.client.post("/json/v5/campaigns", json=body).status_code, 401)
        self.assertEqual(self.client.post("/json/v5/campaigns", json=body, headers={"Authorization": "Bearer wrong"}).status_code, 401)
        result = self.client.post("/json/v5/campaigns", json=body, headers=self.headers).json()["result"]
        self.assertEqual(len(result["Campaigns"]), 2)
        self.assertEqual(result["LimitedBy"], 2)
        body["params"]["SelectionCriteria"] = {"CampaignIds": [101]}
        body["params"]["Page"]["Limit"] = 100
        result = self.client.post("/json/v5/ads", json=body, headers=self.headers).json()["result"]
        self.assertEqual(len(result["Ads"]), 10)

    def test_ads_requires_valid_selection(self):
        params = {"SelectionCriteria": {}, "FieldNames": ["Id"]}
        self.assertEqual(self.client.post("/json/v5/ads", json={"method": "get", "params": params}, headers=self.headers).status_code, 400)
        params["SelectionCriteria"] = {"CampaignIds": list(range(11))}
        self.assertEqual(self.client.post("/json/v5/ads", json={"method": "get", "params": params}, headers=self.headers).status_code, 400)
        params["SelectionCriteria"] = {"CampaignIds": [101]}
        params["FieldNames"] = ["UnknownField"]
        self.assertEqual(self.client.post("/json/v5/ads", json={"method": "get", "params": params}, headers=self.headers).status_code, 400)

    def test_openapi_declares_bearer_authentication(self):
        schema = self.client.get("/openapi.json").json()
        self.assertEqual(schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"], "bearer")
        for path in ("campaigns", "ads", "reports"):
            self.assertEqual(schema["paths"][f"/json/v5/{path}"]["post"]["security"], [{"HTTPBearer": []}])
        self.assertNotIn("security", schema["paths"]["/health"]["get"])

    def test_report_and_invalid_period(self):
        params = {"SelectionCriteria": {"DateFrom": "2026-12-01", "DateTo": "2026-12-01"}, "FieldNames": ["Date", "AdId", "Cost"], "ReportName": "test", "ReportType": "AD_PERFORMANCE_REPORT", "DateRangeType": "CUSTOM_DATE", "Format": "TSV", "IncludeVAT": "NO"}
        self.headers.update({"skipReportHeader": "true", "skipReportSummary": "true"})
        response = self.client.post("/json/v5/reports", json={"params": params}, headers=self.headers)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.headers["retryIn"], "1")
        response = self.client.post("/json/v5/reports", json={"params": params}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.text.splitlines()), 51)
        self.assertEqual(self.client.post("/json/v5/reports", json={"params": params}, headers=self.headers).status_code, 201)
        self.assertEqual(response.text, self.client.post("/json/v5/reports", json={"params": params}, headers=self.headers).text)
        params["SelectionCriteria"]["DateTo"] = "2026-11-30"
        self.assertEqual(self.client.post("/json/v5/reports", json={"params": params}, headers=self.headers).status_code, 400)

    def test_report_header_options_and_invalid_sort(self):
        params = {"SelectionCriteria": {"DateFrom": "2026-12-01", "DateTo": "2026-12-01"}, "FieldNames": ["Date", "AdId"], "ReportName": "format", "ReportType": "AD_PERFORMANCE_REPORT", "DateRangeType": "CUSTOM_DATE", "Format": "TSV", "IncludeVAT": "NO"}
        bad = {**params, "OrderBy": [{}]}
        self.assertEqual(self.client.post("/json/v5/reports", json={"params": bad}, headers=self.headers).status_code, 422)
        self.assertEqual(self.client.post("/json/v5/reports", json={"params": params}, headers=self.headers).status_code, 201)
        response = self.client.post("/json/v5/reports", json={"params": params}, headers=self.headers)
        self.assertTrue(response.text.startswith("format ("))
        self.assertTrue(response.text.endswith("Total rows: 50\n"))

    @patch("direct_etl.clients.yandex_direct.time.sleep")
    def test_client_waits_for_mock_report(self, sleep):
        def send(request):
            response = self.client.request(
                request.method, str(request.url), content=request.content, headers=request.headers
            )
            return httpx.Response(
                response.status_code, headers=response.headers, content=response.content, request=request
            )

        settings = HTTPSettings("http://mock/json/v5", "test", 30, 120)
        with httpx.Client(
            base_url="http://mock/json/v5/",
            headers=self.headers,
            transport=httpx.MockTransport(send),
        ) as http:
            with patch("direct_etl.clients.yandex_direct.httpx.Client", return_value=http):
                client = YandexDirectClient(settings)
                report = client.get_report(date(2026, 12, 1), date(2026, 12, 1))

        self.assertEqual(len(report), 50)
        sleep.assert_called_once_with(1)

    @patch("direct_etl.clients.yandex_direct.time.sleep")
    def test_report_pages_cover_all_ads_without_duplicates(self, sleep):
        def send(request):
            response = self.client.request(request.method, str(request.url), content=request.content, headers=request.headers)
            return httpx.Response(response.status_code, headers=response.headers, content=response.content, request=request)

        settings = HTTPSettings("http://mock/json/v5", "test", 30, 120)
        with httpx.Client(base_url="http://mock/json/v5/", headers=self.headers, transport=httpx.MockTransport(send)) as http:
            with patch("direct_etl.clients.yandex_direct.httpx.Client", return_value=http):
                pages = list(extract_statistics(YandexDirectClient(settings), date(2026, 12, 1), date(2026, 12, 1), 17))

        self.assertEqual([len(page) for page in pages], [17, 17, 16])
        ids = [row["AdId"] for page in pages for row in page]
        self.assertEqual(len(set(ids)), 50)
