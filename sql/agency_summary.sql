SELECT agency,
       COUNT(*) AS total_requests,
       SUM(is_closed) AS closed_requests,
       SUM(valid_closure) AS valid_closed_requests,
       ROUND(AVG(CASE WHEN valid_closure = 1 THEN closure_hours END), 2) AS avg_closure_hours
FROM requests
GROUP BY agency
ORDER BY total_requests DESC, agency;
