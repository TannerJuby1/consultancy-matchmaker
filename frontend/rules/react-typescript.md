# React + TypeScript conventions

- React 19 function components + hooks, TypeScript `strict`. No `any`; use `unknown` and narrow. No `as` casts to silence errors.
- Vite SPA, built to `../backend/static` and served by FastAPI. Dev: Vite on :5173 proxies `/api` to :8000.
- Layout: `src/components/` (presentational), `src/features/<name>/` (screens + their hooks), `src/api/` (client + generated types), `src/lib/` (utilities). Keep files small; one component per file.
- Server state (lists, details, mutations) goes through one data layer (TanStack Query once introduced; until then a small `useApi` hook). Local UI state stays in `useState`. Don't add a global store unless a concrete need appears.
- Every data screen handles **loading, empty, and error** states.
- Forms: controlled inputs, client-side validation mirroring the API's constraints, disabled submit while pending, surface server errors.
- Accessibility basics: labels on inputs, buttons are `<button>`, keyboard reachable.
- Styling: keep it plain and consistent (CSS modules or a single stylesheet). The brief says not to polish the UI while the rest is underdeveloped: function and clarity first.
- Tests: Vitest + Testing Library; test what the user sees and does, mock only `fetch`/the API client. Tests are colocated as `*.test.tsx`.
