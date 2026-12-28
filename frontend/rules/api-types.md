# API types from OpenAPI

- The backend OpenAPI spec is the contract. `backend/openapi.json` is exported by the backend; `src/api/schema.gen.ts` is generated from it with `npm run gen:api`. **Never hand-edit `schema.gen.ts`.**
- Import request/response types from `src/api/types.ts`, which re-exports aliases such as `export type Consultant = components['schemas']['ConsultantRead']`. Don't redeclare API shapes by hand.
- Call the API only through the typed client in `src/api/client.ts` (`openapi-fetch`, base URL `/api`). No ad-hoc `fetch` in components (the health check in the skeleton is the only exception until the client exists).
- After any backend API change: export spec -> `npm run gen:api` -> `npm run typecheck` -> fix drift. Don't cast away errors.
- UI-only view models are separate types with explicit mapping from API types.
