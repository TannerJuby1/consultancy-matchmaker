# Lint, format, type-check

Run from `frontend/` (npm). Before finishing a change all of these pass, with output shown:

- `npm run lint` (oxlint)
- `npm run typecheck` (`tsc -b`)
- `npm run format:check` (Prettier; fix with `npm run format`)
- `npm test` (Vitest)

Prettier config is `.prettierrc` (no semicolons, single quotes, 100 cols). Don't add new lint/format tools or change shared config to hide a failure. Don't format or edit generated files (`src/api/schema.gen.ts`, `../backend/static`).
