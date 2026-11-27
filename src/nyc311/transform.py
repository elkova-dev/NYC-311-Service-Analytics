"""Normalize source records without inferring absent values."""

from datetime import datetime
from typing import Any


def parse_date(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def clean_text(value: Any, default: str = "UNKNOWN") -> str:
    return value.strip() if isinstance(value, str) and value.strip() else default


def transform(raw: dict) -> tuple:
    """Return a row for the requests table. No address/submitter fields are kept."""
    key = clean_text(raw.get("unique_key"), "")
    if not key:
        raise ValueError("Source record is missing unique_key")
    created = parse_date(raw.get("created_date"))
    closed = parse_date(raw.get("closed_date"))
    status = clean_text(raw.get("status"))
    borough = clean_text(raw.get("borough")).upper()
    is_closed = status.casefold() == "closed"
    flags: list[str] = []
    if created is None:
        flags.append("invalid_created_date")
    if raw.get("closed_date") and closed is None:
        flags.append("invalid_closed_date")
    if borough in ("UNKNOWN", "UNSPECIFIED"):
        flags.append("missing_borough")
    if is_closed and closed is None:
        flags.append("closed_missing_date")
    if not is_closed and closed is not None:
        flags.append("not_closed_with_date")
    hours = None
    if created is not None and closed is not None:
        try:
            hours = (closed - created).total_seconds() / 3600
            if hours < 0:
                flags.append("negative_duration")
                hours = None
        except TypeError:
            flags.append("invalid_timezone_pair")
    # For reporting we only treat 'Closed' requests with valid timestamps
    # as measurable closure durations.
    valid_closure = int(is_closed and hours is not None)
    return (
        key,
        created.isoformat(timespec="seconds") if created else None,
        closed.isoformat(timespec="seconds") if closed else None,
        clean_text(raw.get("agency")),
        clean_text(raw.get("complaint_type")),
        clean_text(raw.get("descriptor")),
        borough, status, int(is_closed),
        hours if valid_closure else None,
        valid_closure,
        ";".join(flags),
    )
