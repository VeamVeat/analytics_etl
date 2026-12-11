import importlib.util
import sys
import types
import unittest
from datetime import datetime
from unittest.mock import patch


class LocalDateTime:
    def __init__(self, value):
        self.value = datetime.fromisoformat(value)

    def in_timezone(self, timezone):
        return self.value


class OperatorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sdk = types.ModuleType("airflow.sdk")
        sdk.BaseOperator = object
        spec = importlib.util.spec_from_file_location("operator_for_tests", "src/dags_internals/operators/yandex_direct_etl_operator.py")
        cls.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"airflow": types.ModuleType("airflow"), "airflow.sdk": sdk}):
            spec.loader.exec_module(cls.module)

    def test_manual_requires_period(self):
        with self.assertRaisesRegex(ValueError, "Manual runs"):
            self.module.YandexDirectETLOperator().execute({"dag_run": types.SimpleNamespace(conf={}, run_type="manual")})

    def test_daily_interval_and_hourly_rejection(self):
        operator = self.module.YandexDirectETLOperator()
        context = {"dag_run": types.SimpleNamespace(conf={}, run_type="scheduled"), "data_interval_start": LocalDateTime("2026-12-10T03:00:00"), "data_interval_end": LocalDateTime("2026-12-11T03:00:00")}
        with patch.object(self.module.subprocess, "run") as run:
            operator.execute(context)
            self.assertEqual(run.call_args.args[0][-2:], ["2026-12-10", "2026-12-10"])
        context["data_interval_end"] = LocalDateTime("2026-12-10T04:00:00")
        with self.assertRaisesRegex(ValueError, "whole local calendar days"):
            operator.execute(context)
