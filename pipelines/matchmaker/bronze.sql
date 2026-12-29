-- Bronze: the four departmental extracts, read incrementally with Auto Loader (read_files in a
-- streaming table). Every column stays a raw string, exactly as the department exported it; all
-- cleaning happens in silver. `_source_file` records where each row came from.
-- ${raw_volume_path} comes from the pipeline configuration in databricks.yml.

CREATE OR REFRESH STREAMING TABLE bronze_hr
COMMENT 'HR roster, raw'
AS SELECT *, _metadata.file_path AS _source_file
FROM STREAM read_files(
  '${raw_volume_path}/hr/',
  format => 'csv',
  header => true,
  schema => 'emp_id STRING, full_name STRING, work_email STRING, office STRING, timezone STRING, work_start_hour STRING, work_end_hour STRING'
);

-- One JSON-lines file holds two record types ('project' and 'assignment'); unused fields are null.
CREATE OR REFRESH STREAMING TABLE bronze_psa
COMMENT 'Project / PSA records (projects and assignments), raw'
AS SELECT *, _metadata.file_path AS _source_file
FROM STREAM read_files(
  '${raw_volume_path}/psa/',
  format => 'json',
  schema => 'record STRING, project_id STRING, project_name STRING, client_name STRING, emp_id STRING, role STRING, start_date STRING, end_date STRING, allocation_pct STRING'
);

CREATE OR REFRESH STREAMING TABLE bronze_survey
COMMENT 'Skills survey rows (1-10 scale, skill-name variants, older duplicates), raw'
AS SELECT *, _metadata.file_path AS _source_file
FROM STREAM read_files(
  '${raw_volume_path}/survey/',
  format => 'csv',
  header => true,
  schema => 'emp_id STRING, skill STRING, rating STRING, years_experience STRING, survey_date STRING'
);

CREATE OR REFRESH STREAMING TABLE bronze_requests
COMMENT 'Request log (two timestamp formats, some unknown people), raw'
AS SELECT *, _metadata.file_path AS _source_file
FROM STREAM read_files(
  '${raw_volume_path}/requests/',
  format => 'csv',
  header => true,
  schema => 'request_id STRING, requester_id STRING, expert_id STRING, skill STRING, kind STRING, status STRING, created_at STRING, responded_at STRING'
);
