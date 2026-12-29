-- Silver projects: ids normalized; the client must exist in silver_client.
CREATE OR REFRESH MATERIALIZED VIEW silver_project (
  CONSTRAINT project_id_present EXPECT (project_id IS NOT NULL AND project_id <> '') ON VIOLATION DROP ROW,
  CONSTRAINT project_name_present EXPECT (project_name IS NOT NULL AND project_name <> '') ON VIOLATION DROP ROW
)
COMMENT 'One row per project, with its client name'
AS SELECT
  upper(regexp_replace(p.project_id, '^\\s+|\\s+$', '')) AS project_id,
  regexp_replace(p.project_name, '^\\s+|\\s+$', '') AS project_name,
  cl.client_name
FROM bronze_psa p
JOIN silver_client cl ON cl.client_name = regexp_replace(p.client_name, '^\\s+|\\s+$', '')
WHERE p.record = 'project';
