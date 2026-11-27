SELECT substr(created_at, 1, 10) AS request_date,
       COUNT(*) AS request_count,
       SUM(is_closed) AS closed_count,
       SUM(valid_closure) AS valid_closed_count
FROM requests
WHERE created_at IS NOT NULL
GROUP BY substr(created_at, 1, 10)
ORDER BY request_date;
