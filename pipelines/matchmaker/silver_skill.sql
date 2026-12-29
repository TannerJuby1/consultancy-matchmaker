-- Silver skills: the canonical skill list. `skill_key` is the normalized form every spelling in
-- the survey and request log is matched against (lower-case, '-'/'_' as space, spaces collapsed).
-- tests/test_extracts.py checks this list equals the generator's SKILLS.
CREATE OR REFRESH MATERIALIZED VIEW silver_skill (
  CONSTRAINT skill_name_present EXPECT (skill_name IS NOT NULL) ON VIOLATION DROP ROW
)
COMMENT 'Canonical skills and their alias key'
AS SELECT skill_name, lower(skill_name) AS skill_key
FROM VALUES
  ('Python'), ('SQL'), ('Spark'), ('Databricks'), ('Delta Lake'), ('Data Modeling'), ('dbt'),
  ('Airflow'), ('Kafka'), ('MLflow'), ('Machine Learning'), ('Terraform'), ('AWS'), ('Azure'),
  ('React'), ('TypeScript'), ('FastAPI'), ('Power BI'), ('Data Governance'),
  ('Prompt Engineering')
  AS t(skill_name);
