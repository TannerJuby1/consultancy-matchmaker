import { act, screen, within } from '@testing-library/react'
import { baseRoutes, jsonResponse, me, page, renderApp, stubApi } from './test-utils'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

test('header shows the caller from /api/me and labels the dev user', async () => {
  stubApi({ ...baseRoutes, '/api/consultants': () => jsonResponse(page([])) })
  renderApp('/')
  const header = await screen.findByRole('banner')
  expect(await within(header).findByText(/Local dev user/)).toBeInTheDocument()
  expect(within(header).getByText(/\(dev user\)/i)).toBeInTheDocument()
})

test('nav links reach every top-level page', async () => {
  stubApi({ ...baseRoutes, '/api/consultants': () => jsonResponse(page([])) })
  renderApp('/')
  const nav = await screen.findByRole('navigation')
  expect(within(nav).getByRole('link', { name: 'Discover' })).toHaveAttribute('href', '/')
  expect(within(nav).getByRole('link', { name: 'Projects' })).toHaveAttribute('href', '/projects')
  expect(within(nav).getByRole('link', { name: 'Requests' })).toHaveAttribute('href', '/requests')
})

test('Roadmap panel lists the planned items with disabled, labelled write buttons', async () => {
  stubApi({ ...baseRoutes, '/api/consultants': () => jsonResponse(page([])) })
  renderApp('/')
  const panel = await screen.findByRole('complementary', { name: /roadmap/i })
  const button = await within(panel).findByRole('button', { name: /Request an expert session/ })
  expect(button).toBeDisabled()
  expect(button).toHaveAttribute('title', expect.stringMatching(/coming soon/i))
  expect(within(panel).getByRole('button', { name: /Update my skills/ })).toBeDisabled()
  expect(within(panel).getAllByText(/coming soon/i).length).toBeGreaterThanOrEqual(2)
  expect(within(panel).getByText('Keep proficiency current.')).toBeInTheDocument()
})

test('header shows a waking-up state while /api/me 503s are retried, then user unavailable', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  stubApi({
    ...baseRoutes,
    '/api/me': () => jsonResponse({ detail: 'Database unavailable' }, 503),
    '/api/requests': () => jsonResponse(page([])),
  })
  renderApp('/requests', { productionRetries: true })
  const header = await screen.findByRole('banner')
  expect(await within(header).findByText(/waking up/i)).toBeInTheDocument()
  expect(within(header).queryByText(/User unavailable/)).toBeNull()
  await act(async () => {
    await vi.advanceTimersByTimeAsync(10_000)
  })
  expect(within(header).getByText(/User unavailable/)).toBeInTheDocument()
  expect(within(header).queryByText(/waking up/i)).toBeNull()
})

test('header shows user unavailable on a plain error', async () => {
  stubApi({
    ...baseRoutes,
    '/api/me': () => jsonResponse({ detail: 'boom' }, 500),
    '/api/requests': () => jsonResponse(page([])),
  })
  renderApp('/requests')
  const header = await screen.findByRole('banner')
  expect(await within(header).findByText(/User unavailable/)).toBeInTheDocument()
})

test('a failed refresh of /api/me keeps the cached user and says it could not refresh', async () => {
  let failMe = false
  stubApi({
    ...baseRoutes,
    '/api/me': () => (failMe ? jsonResponse({ detail: 'down' }, 500) : jsonResponse(me)),
    '/api/requests': () => jsonResponse(page([])),
  })
  const { client } = renderApp('/requests')
  const header = await screen.findByRole('banner')
  expect(await within(header).findByText(/Local dev user/)).toBeInTheDocument()

  failMe = true
  await act(async () => {
    await client.refetchQueries({ queryKey: ['me'] })
  })

  expect(await within(header).findByText(/Could not refresh/)).toBeInTheDocument()
  expect(within(header).getByText(/Local dev user/)).toBeInTheDocument()
})

test('Roadmap panel is on every page, not just Discover', async () => {
  stubApi({ ...baseRoutes, '/api/requests': () => jsonResponse(page([])) })
  renderApp('/requests')
  expect(
    await screen.findByRole('button', { name: /Request an expert session/ }),
  ).toBeInTheDocument()
})
