# Declarative Automation Bundles (DAB)

- Everything deployable is defined in `databricks.yml` (and `resources/*.yml` if it grows): the app, its resources, and any jobs/pipelines/schemas. Nothing is created by clicking in the UI except the one-time Lakebase project.
- Workflow: `databricks bundle validate -t dev` -> `databricks bundle deploy -t dev` -> `databricks bundle run matchmaker -t dev`. Run `validate` before every deploy and after every edit to bundle files.
- Use `variables:` for anything environment-specific (Lakebase paths, catalog/schema names). No literals for those in resource definitions.
- The React build output (`backend/static`) is gitignored; keep the `sync.include` entry so it still deploys. Always `npm run build` before `deploy`.
- Prefer bundle-managed resources over manual ones. Adding a Lakehouse piece (job, pipeline, dashboard) means adding it to the bundle, not creating it by hand.
- Report deploy results with the actual CLI output; do not claim a deploy worked without running it.
