# Power BI dashboard guide

The local pipeline exports UTF-8 (BOM) CSV files in `outputs/` when you run
`python -m nyc311 export`.

## Import

1. Open Power BI Desktop (Windows).
2. Choose **Get data > Text/CSV** and select `outputs/requests_for_powerbi.csv`.
3. In Power Query, verify the data types:
   - `created_date` and `closed_date`: **Date** (not Text)
   - `closure_hours`: **Decimal Number**
   - `is_closed` and `valid_closure`: **Whole Number**
   - identifiers: **Text**
4. Name the query `Requests` and choose **Close & Apply**.
5. Optional: also import `data_quality.csv` and `metadata.json` for a provenance page.

## Measures (DAX)

```dax
Total Requests = COUNTROWS(Requests)

Closed Requests =
CALCULATE(COUNTROWS(Requests), Requests[is_closed] = 1)

Valid Closure Records =
CALCULATE(COUNTROWS(Requests), Requests[valid_closure] = 1)

Closure Rate = DIVIDE([Closed Requests], [Total Requests])

Median Closure Hours =
CALCULATE(
    MEDIAN(Requests[closure_hours]),
    Requests[valid_closure] = 1
)
```

`Closure Rate` is an observed status share, **not** SLA attainment or
physical remediation success. Open cases may still close after extraction.

## Suggested one-page layout

- Top row: four KPI cards (total, closed, valid closure records, median hours)
- Line chart: `created_date` vs `Total Requests`
- Bar chart: `borough` vs `Total Requests`
- Horizontal bar: `problem` vs `Total Requests` (Top 10 filter)
- Table: `agency`, `Total Requests`, `Closure Rate`, `Median Closure Hours`
- Slicers: created date, borough, problem, agency
- Footer: "NYC Open Data (erm2-nwe9); period [start, end); extracted [date]"

**Do not use percentages as comparative performance rankings without adjusting
for different problem types, reporting channels, and case age.** A long close
time is not necessarily evidence of poor agency performance.

## Screenshot checklist for GitHub

After building the real report, save `docs/images/powerbi-dashboard.png`
and add it to the README. Do not use screenshots of demo or fabricated data as
if they were real NYC results.
