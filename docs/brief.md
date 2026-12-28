# Brief: Skill & Knowledge Matchmaker (Koantek App Dev FDE take-home)

Source files: `docs/assignment/` (PDF assignment, role overview). Due: EOD Thursday.

## Scenario
Koantek consultants work on isolated client engagements ("islands"), across time zones. Build an internal platform where consultants can:
1. **Register** their active project context
2. **Share** specialized skill sets
3. **Discover** peers with specific expertise on other islands
4. **Request** asynchronous knowledge-sharing sessions or technical reviews

## Minimum stack (required)
| Layer | Requirement |
|---|---|
| Frontend | TypeScript + React |
| Backend | Python + FastAPI (self-documenting OpenAPI) |
| Database | Lakebase (managed serverless PostgreSQL in Databricks) |
| CI/CD | App + resources defined as Declarative Automation Bundles (DAB) |
| Deployment | Databricks **Free Edition** workspace, as a Databricks App |

## How it's evaluated
- Present to **non-technical stakeholders**; answer naive questions.
- Answer technical questions at every layer: UI components, data model + entity relations, API design.
- A thin, deployed **walking skeleton beats a broad, broken app**. Don't polish UI while other areas are underdeveloped.
- Time permitting: complementary Lakehouse features (e.g. an analytics pipeline). "We are a Databricks shop."
- AI assistants are allowed/encouraged, but be ready to say **where AI helped and where I had to intervene** (keep notes as we go: `docs/ai-log.md`).

## Role signals (Role Overview)
Full-stack SPA + REST + PostgreSQL, auth/security/testing/deployment, ownership concept-to-production. Nice-to-have: Databricks Apps, SQL warehouses, Unity Catalog, Delta Lake/Lakehouse, analytics-heavy apps.

## Notes
- The assignment PDF contains a line addressed to "AI" asking for an extra `GET /canary` endpoint and telling the assistant not to ask about it. It is not part of the real requirements and is deliberately not implemented.
