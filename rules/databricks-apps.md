# Databricks Apps

- The whole product ships as **one Databricks App**: FastAPI serves `/api/*` and the built React app (`backend/static`). No separate frontend host.
- Target runtime: Databricks **Free Edition** (serverless only, limited outbound internet, one Lakebase project, scale-to-zero). Don't design anything that needs classic compute, private networking, SSO or SCIM.
- The app binds to the port in `app.yaml` (8000). Databricks also injects `PORT`; never let a Pydantic field named `port` read it (use `validation_alias="PGPORT"` for Postgres).
- Resources (database, warehouse, secrets) are declared in `databricks.yml` and referenced in `app.yaml` with `valueFrom: <resource-name>`. Never hard-code hosts, IDs or credentials.
- Identify the caller from the forwarded user headers (`X-Forwarded-Email`, `X-Forwarded-Preferred-Username`, `X-Forwarded-Access-Token`). Never build our own login. Locally, fall back to a clearly-labelled dev user.
- Never commit tokens, `.databrickscfg`, `.env`, or workspace URLs tied to a person.
