import { createApiClient } from './client'
import type { ConsultantPage, User } from './types'

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json' },
  })
}

test('GET /api/me goes to the same-origin /api path and returns the typed body', async () => {
  const user: User = { email: 'dev@localhost', name: 'Local dev user', is_dev: true }
  const fetchMock = vi.fn().mockResolvedValue(jsonResponse(user))
  const { data, error } = await createApiClient(fetchMock).GET('/api/me')

  expect(error).toBeUndefined()
  expect(data).toEqual(user)
  const request: Request = fetchMock.mock.calls[0][0]
  expect(request.method).toBe('GET')
  expect(new URL(request.url).pathname).toBe('/api/me')
})

test('query params are sent as typed filters on /api/consultants', async () => {
  const page: ConsultantPage = { items: [], total: 0, limit: 5, offset: 0 }
  const fetchMock = vi.fn().mockResolvedValue(jsonResponse(page))
  const { data } = await createApiClient(fetchMock).GET('/api/consultants', {
    params: { query: { skill: 'Delta Lake', min_proficiency: 4, location: 'US', limit: 5 } },
  })

  expect(data).toEqual(page)
  const url = new URL((fetchMock.mock.calls[0][0] as Request).url)
  expect(url.pathname).toBe('/api/consultants')
  expect(url.searchParams.get('skill')).toBe('Delta Lake')
  expect(url.searchParams.get('min_proficiency')).toBe('4')
  expect(url.searchParams.get('location')).toBe('US')
  expect(url.searchParams.get('limit')).toBe('5')
  expect(url.searchParams.has('offset')).toBe(false)
})

test('an error response is returned as `error`, not thrown as data', async () => {
  const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ detail: 'Consultant not found' }, 404))
  const { data, error, response } = await createApiClient(fetchMock).GET(
    '/api/consultants/{consultant_id}',
    { params: { path: { consultant_id: 999 } } },
  )

  expect(data).toBeUndefined()
  expect(response.status).toBe(404)
  expect(error).toEqual({ detail: 'Consultant not found' })
})

test('writes are rejected at compile time (checked by `npm run typecheck`)', () => {
  const client = createApiClient(vi.fn())
  // @ts-expect-error /api/consultants has no POST in the generated schema
  const attempt = () => client.POST('/api/consultants')
  expect(attempt).toBeTypeOf('function') // never called; the @ts-expect-error is the assertion
})
