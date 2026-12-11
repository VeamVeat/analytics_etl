from datetime import date, timedelta
from collections.abc import Iterator

from direct_etl.clients.yandex_direct import YandexDirectClient


def extract_statistics(client: YandexDirectClient, date_from: date, date_to: date, page_size: int = 1000) -> Iterator[list[dict]]:
    if date_from > date_to:
        raise ValueError("Start date must not be later than end date")

    while date_from <= date_to:

        chunk_end = min(date_from + timedelta(days=89), date_to)
        offset = 0

        while True:
            page = client.get_report(date_from, chunk_end, offset, page_size)

            if page:
                yield page

            if len(page) < page_size:
                break

            offset += page_size

        date_from = chunk_end + timedelta(days=1)
