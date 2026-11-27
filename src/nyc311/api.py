"""Read a fixed date window from the official NYC Open Data Socrata API."""

from collections.abc import Iterator
from datetime import date
import os

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import API_URL, SELECT_FIELDS


def validate_dates(start: str, end: str) -> None:
    """Use a complete, half-open date window [start, end)."""
    try:
        first, last = date.fromisoformat(start), date.fromisoformat(end)
    except ValueError as exc:
        raise ValueError("Dates must be YYYY-MM-DD") from exc
    if first >= last:
        raise ValueError("--end must be after --start")
    if first < date(2020, 1, 1):
        raise ValueError("This API dataset contains records from 2020 onward")


def date_filter(start: str, end: str) -> str:
    validate_dates(start, end)
    # Input is date-only, not user-supplied SoQL syntax.
    return (f"created_date >= '{start}T00:00:00' "
            f"AND created_date < '{end}T00:00:00'")


def new_session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = "nyc311-service-analytics/0.1 (educational portfolio project)"
    token = os.getenv("SOCRATA_APP_TOKEN")
    if token:
        session.headers["X-App-Token"] = token
    retry = Retry(
        total=4, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]), respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def source_count(session: requests.Session, start: str, end: str) -> int:
    response = session.get(
        API_URL,
        params={"$select": "count(*) as total", "$where": date_filter(start, end)},
        timeout=(10, 90),
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list) or not payload or "total" not in payload[0]:
        raise ValueError("Unexpected count response from Socrata")
    return int(payload[0]["total"])


def get_pages(
    session: requests.Session, start: str, end: str, page_size: int = 2000,
) -> Iterator[list[dict]]:
    """Yield full pages. Ordering is deterministic for a mostly immutable past window.

    An upstream dataset can still change during pagination. The CLI verifies
    the final count and marks incomplete imports rather than hiding failures.
    """
    validate_dates(start, end)
    if not 1 <= page_size <= 50000:
        raise ValueError("page_size must be 1..50000")
    offset = 0
    while True:
        response = session.get(
            API_URL,
            params={
                "$select": SELECT_FIELDS,
                "$where": date_filter(start, end),
                "$order": "created_date ASC, unique_key ASC",
                "$limit": page_size,
                "$offset": offset,
            },
            timeout=(10, 90),
        )
        response.raise_for_status()
        page = response.json()
        if not isinstance(page, list):
            raise ValueError("Unexpected response: expected a JSON array")
        if not page:
            break
        yield page
        offset += len(page)
        if len(page) < page_size:
            break
