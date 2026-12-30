-- Silver assignments: consultant and project ids normalized and required to exist.
CREATE OR REFRESH MATERIALIZED VIEW silver_assignment (
  CONSTRAINT valid_allocation EXPECT (allocation_pct BETWEEN 0 AND 100) ON VIOLATION DROP ROW,
  CONSTRAINT valid_dates EXPECT (start_date IS NOT NULL AND end_date IS NOT NULL AND start_date <= end_date) ON VIOLATION DROP ROW
)
COMMENT 'Consultant on project, with role, dates and allocation'
AS SELECT
  c.emp_id,
  p.project_id,
  regexp_replace(a.role, '^\\s+|\\s+$', '') AS role,
  try_to_date(regexp_replace(a.start_date, '^\\s+|\\s+$', '')) AS start_date,
  try_to_date(regexp_replace(a.end_date, '^\\s+|\\s+$', '')) AS end_date,
  try_cast(regexp_replace(a.allocation_pct, '^\\s+|\\s+$', '') AS INT) AS allocation_pct
FROM bronze_psa a
JOIN silver_consultant c ON c.emp_id = upper(regexp_replace(a.emp_id, '^\\s+|\\s+$', ''))
JOIN silver_project p ON p.project_id = upper(regexp_replace(a.project_id, '^\\s+|\\s+$', ''))
WHERE a.record = 'assignment';
