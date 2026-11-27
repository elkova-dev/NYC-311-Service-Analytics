-- Closure duration includes only requests flagged as Closed with valid timestamps.
-- Median uses SQLite window functions (not an approximate median).
WITH overall AS (
 SELECT COUNT(*) AS total_requests,
        COALESCE(SUM(is_closed), 0) AS closed_requests,
        COALESCE(SUM(valid_closure), 0) AS valid_closed_requests,
        COALESCE(SUM(CASE WHEN is_closed = 0 THEN 1 ELSE 0 END), 0) AS not_closed_requests,
        ROUND(AVG(CASE WHEN valid_closure = 1 THEN closure_hours END), 2) AS avg_closure_hours
 FROM requests
), sorted AS (
 SELECT closure_hours,
        ROW_NUMBER() OVER (ORDER BY closure_hours) AS row_num,
        COUNT(*) OVER () AS n
 FROM requests WHERE valid_closure = 1
), med AS (
 SELECT ROUND(AVG(closure_hours), 2) AS median_closure_hours
 FROM sorted WHERE row_num IN ((n + 1) / 2, (n + 2) / 2)
)
SELECT overall.*, med.median_closure_hours
FROM overall CROSS JOIN med;
