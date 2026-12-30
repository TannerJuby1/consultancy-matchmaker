-- Silver clients: the distinct client names on the project records.
CREATE OR REFRESH MATERIALIZED VIEW silver_client (
  CONSTRAINT client_name_present EXPECT (client_name IS NOT NULL AND client_name <> '') ON VIOLATION DROP ROW
)
COMMENT 'One row per client'
AS SELECT DISTINCT regexp_replace(client_name, '^\\s+|\\s+$', '') AS client_name
FROM bronze_psa
WHERE record = 'project';
