-- High request volume does not imply high per-capita risk or service failure.
SELECT problem,
       COUNT(*) AS total_requests,
       SUM(is_closed) AS closed_requests,
       SUM(valid_closure) AS valid_closed_requests,
       ROUND(AVG(CASE WHEN valid_closure = 1 THEN closure_hours END), 2) AS avg_closure_hours
FROM requests
GROUP BY problem
ORDER BY total_requests DESC, problem;
