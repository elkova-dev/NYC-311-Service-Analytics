SELECT COUNT(*) AS total_requests,
       SUM(CASE WHEN created_at IS NULL THEN 1 ELSE 0 END) AS invalid_created_date,
       SUM(CASE WHEN borough IN ('UNKNOWN', 'UNSPECIFIED') THEN 1 ELSE 0 END) AS missing_or_unspecified_borough,
       SUM(CASE WHEN instr(';' || quality_flags || ';', ';closed_missing_date;') > 0 THEN 1 ELSE 0 END) AS closed_missing_date,
       SUM(CASE WHEN instr(';' || quality_flags || ';', ';negative_duration;') > 0 THEN 1 ELSE 0 END) AS negative_duration,
       SUM(CASE WHEN instr(';' || quality_flags || ';', ';not_closed_with_date;') > 0 THEN 1 ELSE 0 END) AS not_closed_with_date,
       SUM(CASE WHEN quality_flags <> '' THEN 1 ELSE 0 END) AS rows_with_quality_flags,
       SUM(CASE WHEN valid_closure = 1 THEN 1 ELSE 0 END) AS valid_closed_records
FROM requests;
