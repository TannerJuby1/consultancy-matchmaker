-- Silver consultant skills.
--   * trimming: regexp_replace(x, '^\\s+|\\s+$', '') strips tabs and newlines too, not just spaces
--   * skill spelling: lower-case, '-'/'_' to space, collapse whitespace, trim, then match silver_skill
--   * rating 1-10 -> proficiency 1-5 with ceil(rating / 2)
--   * every raw row is validated BEFORE ranking, so a newer invalid row (rating outside 1-10 or
--     not an integer, negative or missing years, unreadable date) cannot suppress an older valid one
--   * duplicates: the valid row with the latest survey_date wins per (consultant, skill)
--   * inner joins keep only known consultants and known skills
CREATE OR REFRESH MATERIALIZED VIEW silver_consultant_skill (
  CONSTRAINT valid_proficiency EXPECT (proficiency BETWEEN 1 AND 5) ON VIOLATION DROP ROW,
  CONSTRAINT valid_years EXPECT (years_experience >= 0) ON VIOLATION DROP ROW,
  CONSTRAINT survey_date_present EXPECT (survey_date IS NOT NULL) ON VIOLATION DROP ROW
)
COMMENT 'Latest valid surveyed proficiency per consultant and skill'
AS
WITH text_trimmed AS (
  SELECT
    upper(regexp_replace(emp_id, '^\\s+|\\s+$', '')) AS emp_id,
    regexp_replace(
      regexp_replace(regexp_replace(lower(skill), '[-_]', ' '), '\\s+', ' '),
      '^\\s+|\\s+$', ''
    ) AS skill_key,
    regexp_replace(rating, '^\\s+|\\s+$', '') AS rating_text,
    regexp_replace(years_experience, '^\\s+|\\s+$', '') AS years_text,
    regexp_replace(survey_date, '^\\s+|\\s+$', '') AS date_text
  FROM bronze_survey
),
parsed AS (
  SELECT
    emp_id,
    skill_key,
    CASE WHEN rating_text RLIKE '^[0-9]+$' THEN try_cast(rating_text AS INT) END AS rating,
    CASE WHEN years_text RLIKE '^[0-9]+$' THEN try_cast(years_text AS INT) END AS years_experience,
    CASE WHEN date_text RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN try_to_date(date_text) END AS survey_date
  FROM text_trimmed
),
valid AS (
  SELECT * FROM parsed
  WHERE emp_id <> '' AND skill_key <> ''
    AND rating BETWEEN 1 AND 10
    AND years_experience >= 0
    AND survey_date IS NOT NULL
),
ranked AS (
  SELECT *, row_number() OVER (PARTITION BY emp_id, skill_key ORDER BY survey_date DESC) AS rn
  FROM valid
)
SELECT
  r.emp_id,
  s.skill_name,
  CAST(ceil(r.rating / 2.0) AS INT) AS proficiency,
  r.years_experience,
  r.survey_date
FROM ranked r
JOIN silver_consultant c ON c.emp_id = r.emp_id
JOIN silver_skill s ON s.skill_key = r.skill_key
WHERE r.rn = 1;
