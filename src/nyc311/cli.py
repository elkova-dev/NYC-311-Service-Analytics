"""Command-line entry point for the NYC 311 analytics portfolio project."""

import argparse
from pathlib import Path
import subprocess
import sys

from .api import get_pages, new_session, source_count, validate_dates
from .config import DEFAULT_DB, DEFAULT_OUTPUT
from .report import export_all, run_report
from .storage import (begin_import, count_window, finish_import,
                      incomplete_windows, insert_page, open_db)


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nyc311", description="Reproducible NYC 311 analytics pipeline"
    )
    parser.add_argument("--database", type=Path, default=DEFAULT_DB,
                        help="SQLite file (default: data/nyc311.sqlite)")
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("download", help="Download every record in a fixed date window")
    fetch.add_argument("--start", default="2025-10-01", help="Inclusive YYYY-MM-DD")
    fetch.add_argument("--end", default="2025-10-08", help="Exclusive YYYY-MM-DD")
    fetch.add_argument("--page-size", type=int, default=2000)
    export = sub.add_parser("export", help="Generate Power BI-ready CSV files")
    export.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    sub.add_parser("summary", help="Print overall KPIs")
    sub.add_parser("dashboard", help="Launch Streamlit (requires dashboard extra)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)
    if args.command == "dashboard":
        try:
            import streamlit  # noqa: F401
        except ImportError:
            print('Install dashboard dependencies: pip install -e ".[dashboard]"', file=sys.stderr)
            return 2
        from .config import PROJECT_ROOT
        return subprocess.call([sys.executable, "-m", "streamlit", "run",
                                str(PROJECT_ROOT / "src" / "nyc311" / "dashboard.py")])

    if args.command == "download":
        validate_dates(args.start, args.end)
        if not 1 <= args.page_size <= 50000:
            print("Page size must be 1..50000", file=sys.stderr)
            return 2
        print(f"Source: NYC Open Data | created_date [{args.start}, {args.end})")
        print("Checking expected row count...")
        with new_session() as session:
            expected = source_count(session, args.start, args.end)
            print(f"Expected source rows: {expected:,}")
            with open_db(args.database) as conn:
                run_id = begin_import(conn, args.start, args.end, expected)
                downloaded = 0
                try:
                    for page in get_pages(session, args.start, args.end, args.page_size):
                        insert_page(conn, page, run_id)
                        downloaded += len(page)
                        print(f"  Downloaded {downloaded:,}/{expected:,}", end="\r", flush=True)
                    actual = count_window(conn, args.start, args.end)
                    if actual != expected or downloaded != expected:
                        raise RuntimeError(
                            "Record count mismatch (source may have changed during download): "
                            f"source={expected}, received={downloaded}, stored={actual}. "
                            "Rerun download for this date window."
                        )
                except Exception as exc:
                    finish_import(conn, run_id, str(exc))
                    print(f"\nDownload incomplete: {exc}", file=sys.stderr)
                    return 1
                finish_import(conn, run_id)
                print(f"\nImport complete: {actual:,} source records verified")
                print(f"Database: {args.database}")
        return 0

    if not args.database.exists():
        print(f"Database not found: {args.database}. Run 'download' first.", file=sys.stderr)
        return 2
    with open_db(args.database) as conn:
        if incomplete_windows(conn):
            print("One or more imported date windows are incomplete. "
                  "Rerun the failed window(s) before reporting results:", file=sys.stderr)
            for first, last, status in incomplete_windows(conn):
                print(f"  [{first}, {last}): {status}", file=sys.stderr)
            return 1
        if args.command == "export":
            counts = export_all(conn, args.output)
            print(f"Reports saved to {args.output}:")
            for name, rows in counts.items():
                print(f"  {name}.csv: {rows:,} rows")
            print("Power BI instructions: docs/POWER_BI.md")
        elif args.command == "summary":
            headers, rows = run_report(conn, "kpis")
            for row in rows:
                for label, value in zip(headers, row):
                    print(f"{label}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
