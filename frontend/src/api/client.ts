import createClient from 'openapi-fetch'
import type { paths } from './schema.gen'

// The generated paths already start with /api (that is how FastAPI mounts the routes), so the
// base URL is the site origin: calls go to `/api/...` on whatever host serves the app, and the
// Vite dev server proxies `/api` to the backend.
// The default fetch looks up `globalThis.fetch` per call, so tests can stub it after import.
export function createApiClient(fetchImpl?: typeof fetch) {
  return createClient<paths>({
    baseUrl: window.location.origin,
    fetch: fetchImpl ?? ((request) => globalThis.fetch(request)),
  })
}

export const api = createApiClient()
