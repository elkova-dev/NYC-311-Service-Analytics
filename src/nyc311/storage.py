"""Transactional SQLite ingestion and run provenance."""

from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from .transform import transform

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS requests (
  unique_key TEXT PRIMARY KEY,
  created_at TEXT,
  closed_at TEXT,
  agency TEXT NOT NULL,
  problem TEXT NOT NULL,
  problem_detail TEXT NOT NULL,
  borough TEXT NOT NULL,
  status TEXT NOT NULL,
  is_closed INTEGER NOT NULL CHECK (is_closed IN (0,1)),
  closure_hours REAL,
  valid_closure INTEGER NOT NULL CHECK (valid_closure IN (0,1)),
  quality_flags TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_requests_created ON requests(created_at);
CREATE INDEX IF NOT EXISTS idx_requests_borough ON requests(borough);
CREATE INDEX IF NOT EXISTS idx_requests_problem ON requests(problem);
CREATE TABLE IF NOT EXISTS import_runs (
  run_id INTEGER PRIMARY KEY AUTOINCREMENT,
  started_utc TEXT NOT NULL,
  finished_utc TEXT,
  start_date TEXT NOT NULL,
  end_date_exclusive TEXT NOT NULL,
  source_count INTEGER,
  rows_received INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL CHECK (status IN ('running','complete','failed')),
  error TEXT
);
"""

INSERT_SQL = """
INSERT INTO requests (
 unique_key, created_at, closed_at, agency, problem, problem_detail,
 borough, status, is_closed, closure_hours, valid_closure, quality_flags
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(unique_key) DO UPDATE SET
 created_at=excluded.created_at,
 closed_at=excluded.closed_at,
 agency=excluded.agency,
 problem=excluded.problem,
 problem_detail=excluded.problem_detail,
 borough=excluded.borough,
 status=excluded.status,
 is_closed=excluded.is_closed,
 closure_hours=excluded.closure_hours,
 valid_closure=excluded.valid_closure,
 quality_flags=excluded.quality_flags
"""


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def open_db(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(CREATE_SQL)
    return conn


def begin_import(conn: sqlite3.Connection, start: str, end: str, expected: int) -> int:
    """Replace only the requested date window before downloading it again."""
    with conn:
        conn.execute("DELETE FROM requests WHERE created_at >= ? AND created_at < ?",
                     (start, end))
        cur = conn.execute(
            "INSERT INTO import_runs (started_utc,start_date,end_date_exclusive,source_count,status) "
            "VALUES (?,?,?,?,?)", (utcnow(), start, end, expected, "running"),
        )
    return int(cur.lastrowid)


def insert_page(conn: sqlite3.Connection, page: list[dict], run_id: int) -> None:
    rows = [transform(raw) for raw in page]
    with conn:
        conn.executemany(INSERT_SQL, rows)
        conn.execute(
            "UPDATE import_runs SET rows_received = rows_received + ? WHERE run_id = ?",
            (len(rows), run_id),
        )


def finish_import(conn: sqlite3.Connection, run_id: int, error: str | None = None) -> None:
    with conn:
        conn.execute(
            "UPDATE import_runs SET status=?, finished_utc=?, error=? WHERE run_id=?",
            ("failed" if error else "complete", utcnow(), error, run_id),
        )


def count_window(conn: sqlite3.Connection, start: str, end: str) -> int:
    return int(conn.execute(
        "SELECT count(*) FROM requests WHERE created_at >= ? AND created_at < ?",
        (start, end),
    ).fetchone()[0])


def incomplete_windows(conn: sqlite3.Connection) -> list[tuple[str, str, str]]:
    """Return date windows whose most recent import did not complete."""
    return conn.execute("""
        SELECT r.start_date, r.end_date_exclusive, r.status
        FROM import_runs AS r
        INNER JOIN (
            SELECT start_date, end_date_exclusive, MAX(run_id) AS latest_id
            FROM import_runs GROUP BY start_date, end_date_exclusive
        ) AS recent ON r.run_id = recent.latest_id
        WHERE r.status <> 'complete'
        ORDER BY r.start_date
    """).fetchall()
