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

test('nav lists Home, Discover, Projects, Requests, Analytics in that order', async () => {
  stubApi({ ...baseRoutes })
  renderApp('/')
  const nav = await screen.findByRole('navigation', { name: 'Main' })
  const links = within(nav).getAllByRole('link')
  expect(links.map((l) => [l.textContent, l.getAttribute('href')])).toEqual([
    ['Home', '/'],
    ['Discover', '/discover'],
    ['Projects', '/projects'],
    ['Requests', '/requests'],
    ['Analytics', '/analytics'],
  ])
  expect(within(nav).getByRole('link', { name: 'Home' })).toHaveAttribute('aria-current', 'page')
})

test('deep links: / is Home and /discover is Discover', async () => {
  stubApi({ ...baseRoutes, '/api/consultants': () => jsonResponse(page([])) })
  const first = renderApp('/')
  expect(
    await screen.findByRole('heading', { name: /consultant profile yet/i }),
  ).toBeInTheDocument()
  expect(screen.queryByRole('heading', { name: 'Discover consultants' })).toBeNull()
  first.unmount()
  renderApp('/discover')
  expect(await screen.findByRole('heading', { name: 'Discover consultants' })).toBeInTheDocument()
})

test('there is no Roadmap side panel any more', async () => {
  stubApi({ ...baseRoutes, '/api/consultants': () => jsonResponse(page([])) })
  renderApp('/discover')
  await screen.findByRole('heading', { name: 'Discover consultants' })
  expect(screen.queryByRole('complementary')).toBeNull()
  expect(screen.queryByText(/Roadmap/)).toBeNull()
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
