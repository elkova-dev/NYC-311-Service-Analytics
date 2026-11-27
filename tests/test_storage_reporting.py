import csv
import json
from nyc311.storage import (begin_import, count_window, finish_import,
                            incomplete_windows, insert_page, open_db)
from nyc311.report import export_all, run_report


def item(key, created, closed, borough="BROOKLYN", status="Closed", problem="Noise"):
    return {
        "unique_key": str(key), "created_date": created, "closed_date": closed,
        "agency": "NYPD", "borough": borough, "status": status,
        "complaint_type": problem, "descriptor": "Test detail",
    }


def test_end_to_end_sql_and_export(tmp_path):
    db = tmp_path / "data.sqlite"
    with open_db(db) as conn:
        run = begin_import(conn, "2025-10-01", "2025-10-03", expected=4)
        insert_page(conn, [
            item(1, "2025-10-01T00:00:00", "2025-10-01T01:00:00"),
            item(2, "2025-10-01T00:00:00", "2025-10-01T03:00:00"),
            item(3, "2025-10-02T00:00:00", "2025-10-02T05:00:00", borough="Unspecified"),
            item(4, "2025-10-02T12:00:00", None, status="Open"),
        ], run)
        assert count_window(conn, "2025-10-01", "2025-10-03") == 4
        finish_import(conn, run)
        names, rows = run_report(conn, "kpis")
        kpi = dict(zip(names, rows[0]))
        assert kpi["total_requests"] == 4
        assert kpi["closed_requests"] == 3
        assert kpi["not_closed_requests"] == 1
        assert kpi["median_closure_hours"] == 3.0
        names, rows = run_report(conn, "data_quality")
        quality = dict(zip(names, rows[0]))
        assert quality["missing_or_unspecified_borough"] == 1
        counts = export_all(conn, tmp_path / "outputs")
        assert counts["requests_for_powerbi"] == 4
        with (tmp_path / "outputs" / "requests_for_powerbi.csv").open(encoding="utf-8-sig", newline="") as stream:
            exported = list(csv.DictReader(stream))
            assert exported[0]["request_id"] == "1"
            assert not any("address" in column for column in exported[0])
        meta = json.loads((tmp_path / "outputs" / "metadata.json").read_text())
        assert meta["import_runs"][0]["status"] == "complete"
        assert meta["total_rows_in_database"] == 4


def test_window_is_replaced_not_duplicated(tmp_path):
    with open_db(tmp_path / "test.sqlite") as conn:
        run = begin_import(conn, "2025-10-01", "2025-10-03", 1)
        insert_page(conn, [item(1, "2025-10-01T10:00:00", None, status="Open")], run)
        finish_import(conn, run)
        run2 = begin_import(conn, "2025-10-01", "2025-10-03", 1)
        assert count_window(conn, "2025-10-01", "2025-10-03") == 0
        insert_page(conn, [item(1, "2025-10-01T10:00:00", "2025-10-01T15:00:00")], run2)
        finish_import(conn, run2)
        assert count_window(conn, "2025-10-01", "2025-10-03") == 1
        assert run_report(conn, "kpis")[1][0][5] == 5.0


def test_incomplete_window_is_cleared_after_successful_rerun(tmp_path):
    with open_db(tmp_path / "test.sqlite") as conn:
        failed = begin_import(conn, "2025-10-01", "2025-10-02", 1)
        finish_import(conn, failed, "API rate limited")
        assert incomplete_windows(conn) == [("2025-10-01", "2025-10-02", "failed")]
        succeeded = begin_import(conn, "2025-10-01", "2025-10-02", 0)
        finish_import(conn, succeeded)
        assert incomplete_windows(conn) == []
