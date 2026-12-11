import os
import unittest
from unittest.mock import patch

from direct_etl.config import Config as ETLConfig
from mock_api.config import Config as MockConfig


class ConfigTest(unittest.TestCase):
    def test_required_settings_and_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "DATABASE_URL"):
                ETLConfig.from_env()
            with self.assertRaisesRegex(ValueError, "MOCK_API_TOKEN"):
                MockConfig.from_env()

        settings = {
            "DATABASE_URL": "postgresql://localhost/test",
            "DIRECT_API_URL": "http://localhost",
            "DIRECT_API_TOKEN": "test",
            "MOCK_API_TOKEN": "test",
        }
        with patch.dict(os.environ, settings, clear=True):
            self.assertEqual(ETLConfig.from_env().etl.batch_size, 1000)
            self.assertEqual(MockConfig.from_env().port, 8000)
