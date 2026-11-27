# NYC 311 Service Request Analytics

**Python · SQL · SQLite · Streamlit · Power BI**  
A reproducible, local-first data analytics portfolio project built on the
official New York City 311 service requests dataset.

> **Project status: MVP pipeline and dashboard implemented.** Actual NYC data
> must be downloaded before publishing charts or numerical conclusions.
> This repository does **not** contain fabricated analytical results.

## Business problem

New York City receives service requests about noise, streets, sanitation and
other city services. This analysis asks:

1. Which request types generate the highest volume?
2. How does request volume vary by borough and over time?
3. Among administratively closed requests with valid timestamps, what are the
   observed closure times?
4. How much missing or inconsistent data could distort those conclusions?

The goal is to translate public operational data into a transparent report
rather than to rank agencies on potentially unfair raw averages.

## Data source

[NYC Open Data - 311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/d/erm2-nwe9)
(dataset ID `erm2-nwe9`, updated daily). The dataset was split into
2020-present and 2010-2019 in December 2025; the API column names
`complaint_type` and `descriptor` remain unchanged despite public-facing
labels "Problem" and "Problem Detail". See [NYC dataset update](https://www.nyc.gov/opendata/news/all-news/311-Service-Requests-Updates).

Default initial window: **October 1-7, 2025**, in the dataset's created-date
calendar (end exclusive: October 8). The importer downloads **all** rows in
that window, checks source counts, and stores them in local SQLite.
No paid service or API key is required for an initial run. An optional
`SOCRATA_APP_TOKEN` can be set if rate limits become an issue.

## Quick start (Windows PowerShell)

Requires Python 3.11+ and an Internet connection for fetching real data.
For a one-click first run, double-click **`START_WINDOWS.bat`** in the project folder.
It creates a virtual environment, installs dependencies, downloads the
complete initial date window, exports data and opens the dashboard.
You can also open PowerShell in the project folder and run these commands:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dashboard,dev]"
.\.venv\Scripts\python.exe -m nyc311 download --start 2025-10-01 --end 2025-10-08
.\.venv\Scripts\python.exe -m nyc311 summary
.\.venv\Scripts\python.exe -m nyc311 export
.\.venv\Scripts\python.exe -m nyc311 dashboard
```

The dashboard should open in your browser at the URL printed by Streamlit.
To stop it, press `Ctrl+C` in PowerShell.

### Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dashboard,dev]'
.venv/bin/python -m nyc311 download --start 2025-10-01 --end 2025-10-08
.venv/bin/python -m nyc311 export
.venv/bin/python -m nyc311 dashboard
```

The complete October 2025 period can be downloaded later with:

```powershell
.\.venv\Scripts\python.exe -m nyc311 download --start 2025-10-01 --end 2025-11-01
```

This takes longer. **Do not present a one-week analysis as representative of a
full month or year.** Results from different imports remain in the database
unless an overlapping date window is re-imported (that window is replaced).

Developer instructions in Russian: [`docs/SETUP_RU.md`](docs/SETUP_RU.md).

## Architecture

```text
NYC 311 Socrata API (erm2-nwe9)
            |
       Python requests
       (pagination + retry + row-count check)
            |
       transform.py (quality flags)
            |
     SQLite local database
        /             \
  SQL report queries   Streamlit dashboard
        |
  CSV exports + metadata.json
        |
   Power BI Desktop
```

## Project structure

```text
src/nyc311/api.py        # Official API ingestion
src/nyc311/transform.py  # Parsing, validation and quality flags
src/nyc311/storage.py    # SQLite schema, transactions and provenance
src/nyc311/report.py     # Export SQL results to Power BI-ready CSV
src/nyc311/dashboard.py  # Interactive local dashboard
src/nyc311/cli.py        # download / summary / export / dashboard
sql/                     # Readable KPI and aggregation SQL
outputs/                 # Generated CSVs and metadata (gitignored)
data/                    # Local SQLite database (gitignored)
tests/                   # Deterministic tests with no external API calls
docs/POWER_BI.md         # Power BI instructions and DAX examples
docs/METHODOLOGY.md      # KPI definitions and analytical caveats
docs/FINDINGS.md         # Template for actual, evidence-based findings
```

## Analytical quality safeguards

- `unique_key` is the unique request identifier; repeated fetches replace
  the selected date window instead of silently duplicating rows.
- Source count and downloaded/stored counts are compared after every import;
  incomplete imports are clearly marked as failed.
- Missing or negative closure durations are flagged and excluded from duration
  metrics; open cases are not treated as zero-hour closures.
- Raw source requests are filtered by `created_date`, not `closed_date`.
- No home addresses, coordinates or contact details are stored.
- Administrative closure **does not equal confirmed issue resolution**.
- Borough totals are raw counts, **not per-capita rates**.

Detailed definitions: [methodology](docs/METHODOLOGY.md).

## SQL and Power BI

SQL scripts in [`sql/`](sql/) calculate KPI totals, true median closure time,
daily trends, borough/agency/problem breakdowns and quality indicators.

`python -m nyc311 export` writes CSV files plus `metadata.json` under
`outputs/`. Open [`docs/POWER_BI.md`](docs/POWER_BI.md) to build a report in
Power BI Desktop from `requests_for_powerbi.csv` with DAX measures.

## Tests

```bash
python -m pytest -q
```

Tests use synthetic fixtures **only** for validation and do not make external
API requests. CI runs the test suite on GitHub Actions.

## Current limitations

- No packaged `.pbix` dashboard yet; Power BI setup and measures are provided.
- There are no verified business findings until official records are imported.
- Offset pagination with stable ordering is count-checked, not an immutable
  source snapshot; source updates during a download can still affect values.
- Single-machine SQLite/Streamlit implementation, not an enterprise data lake.
- This is exploratory descriptive analysis, not causal impact estimation,
  official NYC service performance reporting, or SLA-compliance certification.

## Next milestones

- [x] Official-source importer with provenance, SQLite storage and tests
- [x] SQL queries, quality checks and Power BI CSV export
- [x] Local interactive Streamlit dashboard
- [ ] Run and verify complete official-source import
- [ ] Build, validate and screenshot Power BI dashboard
- [ ] Write evidence-backed results, recommendations and case-study narrative
- [ ] Add cohort-based comparison of closure times and year-over-year trends

**License:** MIT (see [LICENSE](LICENSE)).  
**Data attribution:** City of New York, NYC Open Data, NYC311.
