"""Export transparent SQL queries as flat CSV tables for Power BI and Excel."""

import csv
import json
from pathlib import Path
import sqlite3

from .config import DATASET_PAGE, PROJECT_ROOT
from .storage import utcnow

REPORTS = (
    "kpis", "daily_volume", "borough_summary", "problem_summary",
    "agency_summary", "data_quality", "requests_for_powerbi",
)


def run_report(conn: sqlite3.Connection, name: str) -> tuple[list[str], list[tuple]]:
    if name not in REPORTS:
        raise ValueError(f"Unknown report: {name}")
    sql = (PROJECT_ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8")
    cursor = conn.execute(sql)
    return [column[0] for column in cursor.description], cursor.fetchall()


def export_all(conn: sqlite3.Connection, directory: Path) -> dict[str, int]:
    directory.mkdir(parents=True, exist_ok=True)
    sizes: dict[str, int] = {}
    for name in REPORTS:
        headers, rows = run_report(conn, name)
        with (directory / f"{name}.csv").open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            writer.writerows(rows)
        sizes[name] = len(rows)

    runs = [dict(zip(["run_id", "start_date", "end_date_exclusive", "status", "source_count", "rows_received", "finished_utc"], row))
            for row in conn.execute("""
            SELECT run_id, start_date, end_date_exclusive, status,
                   source_count, rows_received, finished_utc
            FROM import_runs ORDER BY run_id
            """)]
    meta = {
        "source": DATASET_PAGE,
        "dataset_id": "erm2-nwe9",
        "exported_utc": utcnow(),
        "total_rows_in_database": conn.execute("SELECT count(*) FROM requests").fetchone()[0],
        "import_runs": runs,
        "report_rows": sizes,
        "interpretation": (
            "Completed requests with valid non-negative close times only for duration metrics. "
            "Closed does not prove physical resolution; results are not official SLA compliance."
        ),
    }
    (directory / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return sizes
