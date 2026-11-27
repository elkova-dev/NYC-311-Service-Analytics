from nyc311.transform import transform, parse_date


def record(**changes):
    item = {
        "unique_key": "111", "created_date": "2025-10-01T10:00:00",
        "closed_date": "2025-10-02T10:00:00", "agency": "DOT",
        "complaint_type": "Street Condition", "descriptor": "Pothole",
        "borough": "BROOKLYN", "status": "Closed",
    }
    item.update(changes)
    return item


def test_valid_closed_is_24_hours():
    row = transform(record())
    assert row[0] == "111"
    assert row[9] == 24.0
    assert row[10] == 1
    assert row[11] == ""


def test_open_request_does_not_have_closure_duration():
    row = transform(record(status="Open", closed_date=None))
    assert row[8] == 0
    assert row[9] is None
    assert row[10] == 0


def test_missing_close_date_is_flagged():
    row = transform(record(closed_date=None))
    assert "closed_missing_date" in row[11]
    assert row[9] is None


def test_negative_duration_is_excluded():
    row = transform(record(closed_date="2025-09-29T12:00:00"))
    assert row[9] is None
    assert "negative_duration" in row[11]


def test_missing_borough_is_flagged():
    row = transform(record(borough="Unspecified"))
    assert row[6] == "UNSPECIFIED"
    assert "missing_borough" in row[11]


def test_invalid_date_and_missing_id():
    assert parse_date("garbage") is None
    assert "invalid_created_date" in transform(record(created_date="bad"))[11]
    try:
        transform(record(unique_key=""))
    except ValueError:
        pass
    else:
        raise AssertionError("Missing id must fail")
