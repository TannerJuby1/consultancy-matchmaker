-- Silver requests, in three small views that share one set of rules:
--   silver_request_checked: normalize everything, look up requester, expert and skill, parse the
--                           timestamps, and set `reject_reason` (first match wins):
--                             unknown_requester, unknown_expert, unknown_skill,
--                             bad_timestamp (created_at missing/unparseable, or responded_at
--                             present but unparseable; never silently turned into NULL)
--   silver_request:         rows with no reject_reason
--   silver_rejects:         rows with a reject_reason, never in silver_request
-- Timestamps arrive as '2026-11-10T10:49:00Z' (ISO, UTC) or '11/10/2026 10:49' (US, read as UTC;
-- the pipeline sets spark.sql.session.timeZone=UTC). Blank responded_at (open requests) is NULL.
-- Trimming uses regexp_replace(x, '^\\s+|\\s+$', '') so tabs and newlines count as whitespace.
CREATE OR REFRESH MATERIALIZED VIEW silver_request_checked
COMMENT 'Normalized request log with a reject_reason for rows that cannot enter silver_request'
AS
WITH trimmed AS (
  SELECT
    regexp_replace(request_id, '^\\s+|\\s+$', '') AS request_id,
    requester_id AS raw_requester_id,
    expert_id AS raw_expert_id,
    upper(regexp_replace(requester_id, '^\\s+|\\s+$', '')) AS requester_emp_id,
    upper(regexp_replace(expert_id, '^\\s+|\\s+$', '')) AS expert_emp_id,
    regexp_replace(
      regexp_replace(regexp_replace(lower(skill), '[-_]', ' '), '\\s+', ' '),
      '^\\s+|\\s+$', ''
    ) AS skill_key,
    lower(regexp_replace(kind, '^\\s+|\\s+$', '')) AS kind,
    lower(regexp_replace(status, '^\\s+|\\s+$', '')) AS status,
    nullif(regexp_replace(created_at, '^\\s+|\\s+$', ''), '') AS created_text,
    nullif(regexp_replace(responded_at, '^\\s+|\\s+$', ''), '') AS responded_text,
    _source_file
  FROM bronze_requests
),
cleaned AS (
  SELECT
    *,
    coalesce(try_to_timestamp(created_text), try_to_timestamp(created_text, 'MM/dd/yyyy HH:mm')) AS created_at,
    coalesce(try_to_timestamp(responded_text), try_to_timestamp(responded_text, 'MM/dd/yyyy HH:mm')) AS responded_at
  FROM trimmed
)
SELECT
  q.request_id,
  q.raw_requester_id,
  q.raw_expert_id,
  q.requester_emp_id,
  q.expert_emp_id,
  requester.email AS requester_email,
  expert.email AS expert_email,
  s.skill_name,
  q.kind,
  q.status,
  q.created_at,
  q.responded_at,
  CASE
    WHEN requester.emp_id IS NULL THEN 'unknown_requester'
    WHEN expert.emp_id IS NULL THEN 'unknown_expert'
    WHEN s.skill_name IS NULL THEN 'unknown_skill'
    WHEN q.created_at IS NULL OR (q.responded_text IS NOT NULL AND q.responded_at IS NULL) THEN 'bad_timestamp'
  END AS reject_reason,
  q._source_file
FROM cleaned q
LEFT JOIN silver_consultant requester ON requester.emp_id = q.requester_emp_id
LEFT JOIN silver_consultant expert ON expert.emp_id = q.expert_emp_id
LEFT JOIN silver_skill s ON s.skill_key = q.skill_key;

CREATE OR REFRESH MATERIALIZED VIEW silver_request (
  CONSTRAINT request_id_present EXPECT (request_id IS NOT NULL AND request_id <> '') ON VIOLATION DROP ROW,
  CONSTRAINT valid_kind EXPECT (kind IN ('session', 'review')) ON VIOLATION DROP ROW,
  CONSTRAINT valid_status EXPECT (status IN ('open', 'accepted', 'completed', 'declined')) ON VIOLATION DROP ROW,
  CONSTRAINT created_at_parsed EXPECT (created_at IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT response_not_before_creation EXPECT (responded_at IS NULL OR responded_at >= created_at) ON VIOLATION DROP ROW,
  CONSTRAINT different_people EXPECT (requester_emp_id <> expert_emp_id) ON VIOLATION DROP ROW
)
COMMENT 'Requests between known consultants for a known skill with readable timestamps'
AS SELECT
  request_id, requester_emp_id, expert_emp_id, requester_email, expert_email, skill_name,
  kind, status, created_at, responded_at
FROM silver_request_checked
WHERE reject_reason IS NULL;

CREATE OR REFRESH MATERIALIZED VIEW silver_rejects
COMMENT 'Request-log rows that could not be matched, each with the reason'
AS SELECT request_id, reject_reason AS reason, raw_requester_id, raw_expert_id, _source_file
FROM silver_request_checked
WHERE reject_reason IS NOT NULL;
