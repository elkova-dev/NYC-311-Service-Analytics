import pytest
from nyc311.api import date_filter, get_pages, source_count, validate_dates


class Response:
    def __init__(self, data):
        self.data = data
    def raise_for_status(self):
        return None
    def json(self):
        return self.data


class Session:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []
    def get(self, url, params, timeout):
        self.calls.append((url, params, timeout))
        return Response(next(self.responses))


def test_date_filter_and_validation():
    assert "created_date < '2025-10-08T00:00:00'" in date_filter("2025-10-01", "2025-10-08")
    with pytest.raises(ValueError):
        validate_dates("2025-11-01", "2025-10-01")
    with pytest.raises(ValueError):
        validate_dates("2019-01-01", "2019-02-01")
    with pytest.raises(ValueError):
        validate_dates("today", "2025-02-01")


def test_count_and_paginated_rows():
    session = Session([[{"total": "3"}], [{"unique_key": "1"}, {"unique_key": "2"}], [{"unique_key": "3"}]])
    assert source_count(session, "2025-10-01", "2025-10-08") == 3
    pages = list(get_pages(session, "2025-10-01", "2025-10-08", page_size=2))
    assert [len(page) for page in pages] == [2, 1]
    assert session.calls[1][1]["$offset"] == 0
    assert session.calls[2][1]["$offset"] == 2
    assert session.calls[1][1]["$order"] == "created_date ASC, unique_key ASC"
