import { QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import App from './App'
import { createQueryClient } from './lib/queryClient'
import { Probe } from './test-probe'

export function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json' },
  })
}

type Handler = (url: URL) => Response | Promise<Response>

// Stubs `fetch` (the only boundary we mock). Routes are matched on the request path; anything
// unmatched answers 404 so a forgotten route fails loudly instead of hanging.
export function stubApi(routes: Record<string, Handler>) {
  const seen: URL[] = []
  const fetchMock = vi.fn(async (request: Request) => {
    const url = new URL(request.url)
    seen.push(url)
    const handler = routes[url.pathname]
    return handler ? handler(url) : jsonResponse({ detail: `no stub for ${url.pathname}` }, 404)
  })
  vi.stubGlobal('fetch', fetchMock)
  return { fetchMock, seen }
}

// Retries are off by default so error tests are instant; pass `productionRetries` to use the
// real query-client defaults (the retry policy itself is what such a test is about).
export function renderApp(path = '/', options: { productionRetries?: boolean } = {}) {
  const client = options.productionRetries
    ? createQueryClient()
    : createQueryClient({ retry: false })
  const result = render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <Probe />
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return { ...result, client }
}

export const me = { email: 'dev@localhost', name: 'Local dev user', is_dev: true }

export const roadmap = {
  items: [
    {
      id: 'request-expert-session',
      title: 'Request an expert session',
      description: 'Ask a consultant with the right skill.',
      status: 'planned',
    },
    {
      id: 'respond-to-request',
      title: 'Accept or decline a request',
      description: 'Experts respond to incoming requests.',
      status: 'planned',
    },
    {
      id: 'update-skills',
      title: 'Update my skills',
      description: 'Keep proficiency current.',
      status: 'planned',
    },
  ],
}

export const skills = {
  items: [
    { id: 1, name: 'Delta Lake', consultant_count: 2 },
    { id: 2, name: 'Spark', consultant_count: 3 },
  ],
  total: 2,
  limit: 100,
  offset: 0,
}

export function consultant(id: number, name: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    name,
    email: `${name.toLowerCase().replace(' ', '.')}@example.com`,
    office: 'US',
    timezone: 'America/New_York',
    work_start_hour: 9,
    work_end_hour: 17,
    available: true,
    skills: [{ skill_id: 1, name: 'Delta Lake', proficiency: 4, years_experience: 3 }],
    ...extra,
  }
}

export function page<T>(items: T[], total = items.length, limit = 25, offset = 0) {
  return { items, total, limit, offset }
}

// Routes most pages need (header, coming-soon dialog text, skill dropdown).
export const baseRoutes: Record<string, Handler> = {
  '/api/me': () => jsonResponse(me),
  '/api/me/profile': () => jsonResponse({ detail: 'No consultant profile for you yet' }, 404),
  '/api/roadmap': () => jsonResponse(roadmap),
  '/api/skills': () => jsonResponse(skills),
}
