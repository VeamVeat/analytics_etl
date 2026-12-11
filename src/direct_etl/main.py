import argparse
import logging
import sys
from datetime import date

from direct_etl.config import Config
from direct_etl.services.pipeline import YandexDirectETLPipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Load Yandex Direct data")
    parser.add_argument("date_from", type=date.fromisoformat)
    parser.add_argument("date_to", type=date.fromisoformat)
    args = parser.parse_args()
    config = Config.from_env()
    logging.basicConfig(level=config.app.log_level.upper(), stream=sys.stdout)
    YandexDirectETLPipeline(config).run(args.date_from, args.date_to)


if __name__ == "__main__":
    main()
