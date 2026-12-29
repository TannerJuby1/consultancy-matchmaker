import { render, screen } from '@testing-library/react'
import App from './App'

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json' },
  })
}

afterEach(() => vi.unstubAllGlobals())

test('shows the API health status from GET /api/health', async () => {
  const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: 'ok' }))
  vi.stubGlobal('fetch', fetchMock)
  render(<App />)
  expect(await screen.findByText(/API status: ok/)).toBeInTheDocument()
  expect(new URL((fetchMock.mock.calls[0][0] as Request).url).pathname).toBe('/api/health')
})

test('shows unreachable when the request fails', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('network down')))
  render(<App />)
  expect(await screen.findByText(/API status: unreachable/)).toBeInTheDocument()
})

test('shows unreachable when the API answers with an error', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ detail: 'boom' }, 500)))
  render(<App />)
  expect(await screen.findByText(/API status: unreachable/)).toBeInTheDocument()
})
