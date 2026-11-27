# Data methodology and limitations

## Research question

Which issues account for the most NYC 311 service requests in the selected
period, and how do administrative closure times vary across types and boroughs?

## Source and time window

- NYC Open Data: [311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/d/erm2-nwe9)
- Dataset ID: `erm2-nwe9`; public Socrata API
- Initial reproducible window: `2025-10-01` inclusive to `2025-10-08` exclusive
- `created_date` is a floating timestamp in the source dataset; the pipeline
  uses its calendar date as published, not a guessed UTC conversion.
- Date window is based on **creation date**, not closure date.
- Data are updated daily; a historical request's status may still change.

## Processing

1. Count all eligible source rows in the fixed window.
2. Download all rows with explicit `created_date, unique_key` ordering in pages.
3. Retain only the identifier, times, agency, complaint type, problem detail,
   borough and status. Exact locations and addresses are not collected.
4. Validate dates, normalize empty categories, detect quality issues.
5. Compute elapsed hours only if `status == Closed`, timestamps parse correctly,
   and `closed_date >= created_date`.
6. Insert into SQLite using the unique request identifier as primary key.
7. Compare received and stored row counts with source count. If inconsistent,
   mark the import incomplete; do not publish its results.
8. Export query outputs and `metadata.json` for data lineage.

## Definition of KPIs

- `Total Requests`: rows in the extracted snapshot (not number of residents).
- `Closed Requests`: rows where source status is exactly `Closed` (case-insensitive).
- `Valid Closure Records`: closed rows with parsable non-negative elapsed time.
- `Median Closure Hours`: median of elapsed time for valid closure records.
- `Closure Rate`: fraction with source status `Closed`; not an official SLA.

## Bias, comparability, limitations

- **Censoring:** recently created cases may still be open; a fair time-to-close
  comparison needs maturity windows / survival analysis.
- **Service mix:** case types differ in difficulty and procedures. Comparing
  agencies by raw averages is usually misleading.
- **Population:** raw complaint counts by borough are *not* per-capita rates.
- **Reporting bias:** 311 records reflect reporting, not all underlying events.
- **Closure semantics:** administrative closure does not prove that the issue
  was resolved to the resident's satisfaction.
- **Extract timing:** source statuses can change; include extraction date in
  every public chart / report.
- **Pagination:** ordered offset pagination is reproducible for a stable source,
  but concurrent changes can alter offsets. Row-count validation detects some
  but not all concurrent edits; a fully immutable snapshot would be stronger.
- **Missing fields:** unresolved or missing/invalid closure dates are excluded
  from duration summaries, not assigned zero hours.
- **Privacy:** export omits addresses, coordinates, incident locations and
  submitter details.

## Analyst deliverables

When the real dataset has been downloaded, fill in `docs/FINDINGS.md` with
actual chart values and recommendations. Never put hypothetical conclusions
in a finished portfolio case study.
