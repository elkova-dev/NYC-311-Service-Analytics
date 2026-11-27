-- Detail table for Power BI: no submitter, address, or exact-location fields.
-- 'Closed' only means administrative closure in the source dataset.
SELECT unique_key AS request_id,
       substr(created_at, 1, 10) AS created_date,
       substr(closed_at, 1, 10) AS closed_date,
       borough, agency, problem, problem_detail, status,
       is_closed,
       valid_closure,
       ROUND(closure_hours, 4) AS closure_hours,
       quality_flags
FROM requests
ORDER BY created_at, unique_key;
