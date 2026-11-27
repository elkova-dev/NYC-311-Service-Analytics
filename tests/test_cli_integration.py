"""Run the real CLI on mocked official API responses, without network access."""

from contextlib import nullcontext
from unittest.mock import patch

from nyc311.cli import main
from nyc311.storage import open_db


def test_cli_download_summary_export(tmp_path, capsys):
    db = tmp_path / "local.sqlite"
    output = tmp_path / "powerbi"
    record = {
        "unique_key": "55001", "created_date": "2025-10-01T08:00:00",
        "closed_date": "2025-10-01T12:00:00", "agency": "DOT",
        "borough": "QUEENS", "complaint_type": "Street Condition",
        "descriptor": "Pothole", "status": "Closed",
    }
    with (patch("nyc311.cli.new_session", return_value=nullcontext(object())),
          patch("nyc311.cli.source_count", return_value=1),
          patch("nyc311.cli.get_pages", return_value=iter([[record]]))):
        assert main(["--database", str(db), "download", "--start", "2025-10-01", "--end", "2025-10-02"]) == 0
    assert main(["--database", str(db), "summary"]) == 0
    assert "median_closure_hours: 4.0" in capsys.readouterr().out
    assert main(["--database", str(db), "export", "--output", str(output)]) == 0
    assert (output / "requests_for_powerbi.csv").exists()
    assert (output / "metadata.json").exists()
    with open_db(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 1
