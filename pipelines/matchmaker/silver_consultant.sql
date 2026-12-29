-- Silver consultants: ids trimmed and upper-cased, emails trimmed and lower-cased.
-- Rows failing an expectation are dropped (counts show on the pipeline's data-quality tab).
CREATE OR REFRESH MATERIALIZED VIEW silver_consultant (
  CONSTRAINT emp_id_present EXPECT (emp_id IS NOT NULL AND emp_id <> '') ON VIOLATION DROP ROW,
  CONSTRAINT valid_email EXPECT (email RLIKE '^[^@ ]+@[^@ ]+[.][^@ ]+$') ON VIOLATION DROP ROW,
  CONSTRAINT valid_office EXPECT (office IN ('US', 'India')) ON VIOLATION DROP ROW,
  CONSTRAINT valid_hours EXPECT (
    work_start_hour >= 0 AND work_start_hour < work_end_hour AND work_end_hour <= 24
  ) ON VIOLATION DROP ROW
)
COMMENT 'One clean row per consultant'
AS SELECT
  upper(regexp_replace(emp_id, '^\\s+|\\s+$', '')) AS emp_id,
  regexp_replace(full_name, '^\\s+|\\s+$', '') AS full_name,
  lower(regexp_replace(work_email, '^\\s+|\\s+$', '')) AS email,
  regexp_replace(office, '^\\s+|\\s+$', '') AS office,
  regexp_replace(timezone, '^\\s+|\\s+$', '') AS timezone,
  try_cast(regexp_replace(work_start_hour, '^\\s+|\\s+$', '') AS INT) AS work_start_hour,
  try_cast(regexp_replace(work_end_hour, '^\\s+|\\s+$', '') AS INT) AS work_end_hour
FROM bronze_hr;
