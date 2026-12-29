-- Gold: the three analytics tables the app reads through the SQL warehouse.
-- Definitions: location = office (US | India); supply = consultants with proficiency >= 3;
-- demand = all requests; collaboration flow = requester office -> expert office.

CREATE OR REFRESH MATERIALIZED VIEW gold_skill_coverage
COMMENT 'Consultants per skill and office, with average proficiency'
AS SELECT
  cs.skill_name AS skill,
  c.office,
  COUNT(*) AS consultant_count,
  round(avg(cs.proficiency), 2) AS avg_proficiency
FROM silver_consultant_skill cs
JOIN silver_consultant c ON c.emp_id = cs.emp_id
GROUP BY cs.skill_name, c.office;

CREATE OR REFRESH MATERIALIZED VIEW gold_skill_demand_supply
COMMENT 'Requests per skill versus consultants who have it at proficiency >= 3'
AS SELECT
  s.skill_name AS skill,
  coalesce(d.request_count, 0) AS request_count,
  coalesce(p.supply_count, 0) AS supply_count
FROM silver_skill s
LEFT JOIN (
  SELECT skill_name, COUNT(*) AS request_count FROM silver_request GROUP BY skill_name
) d ON d.skill_name = s.skill_name
LEFT JOIN (
  SELECT skill_name, COUNT(*) AS supply_count
  FROM silver_consultant_skill WHERE proficiency >= 3 GROUP BY skill_name
) p ON p.skill_name = s.skill_name;

CREATE OR REFRESH MATERIALIZED VIEW gold_collab_flow
COMMENT 'Requests from requester office to expert office, by status'
AS SELECT
  rc.office AS requester_office,
  ec.office AS expert_office,
  r.status,
  COUNT(*) AS request_count
FROM silver_request r
JOIN silver_consultant rc ON rc.emp_id = r.requester_emp_id
JOIN silver_consultant ec ON ec.emp_id = r.expert_emp_id
GROUP BY rc.office, ec.office, r.status;
