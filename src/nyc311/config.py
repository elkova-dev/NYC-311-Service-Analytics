"""Configuration and paths for a local, reproducible analytics project."""

import os
from pathlib import Path

DATASET_ID = "erm2-nwe9"  # NYC 311, 2020-present (API field names unchanged)
API_URL = f"https://data.cityofnewyork.us/resource/{DATASET_ID}.json"
DATASET_PAGE = "https://data.cityofnewyork.us/d/erm2-nwe9"
SELECT_FIELDS = (
    "unique_key,created_date,closed_date,agency,complaint_type,"
    "descriptor,borough,status"
)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = Path(os.environ.get("NYC311_DB", PROJECT_ROOT / "data" / "nyc311.sqlite"))
DEFAULT_OUTPUT = PROJECT_ROOT / "outputs"
