from mock_api.schemas import Page


def paginate(
    items: list[dict],
    page: Page | None,
) -> tuple[list[dict], int | None]:
    page = page or Page()

    offset = page.Offset
    end = offset + page.Limit

    limited_by = end if end < len(items) else None

    return items[offset:end], limited_by


def select_fields(
    items: list[dict],
    field_names: list[str],
) -> list[dict]:
    return [
        {
            field: item[field]
            for field in field_names
            if field in item
        }
        for item in items
    ]
