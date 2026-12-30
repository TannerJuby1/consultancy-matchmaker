import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { baseRoutes, jsonResponse, page, renderApp, stubApi } from '../../test-utils'

afterEach(() => vi.unstubAllGlobals())

function request(id: number, kind: string, status: string, skill: string) {
  return {
    id,
    kind,
    status,
    created_at: '2026-03-01T10:00:00Z',
    responded_at: null,
    skill: { id: 1, name: skill },
    requester: { id: 1, name: 'Ada Lovelace' },
    expert: { id: 2, name: 'Grace Hopper' },
  }
}

const all = [
  request(1, 'session', 'open', 'Spark'),
  request(2, 'review', 'completed', 'Delta Lake'),
]

function requestsRoute(url: URL) {
  const status = url.searchParams.get('status')
  const kind = url.searchParams.get('kind')
  return jsonResponse(
    page(all.filter((r) => (!status || r.status === status) && (!kind || r.kind === kind))),
  )
}

test('lists requests with skill, people, kind and status', async () => {
  stubApi({ ...baseRoutes, '/api/requests': requestsRoute })
  renderApp('/requests')
  expect(await screen.findByText('Spark')).toBeInTheDocument()
  expect(screen.getByText('Delta Lake')).toBeInTheDocument()
  expect(screen.getAllByRole('link', { name: 'Ada Lovelace' })[0]).toHaveAttribute(
    'href',
    '/consultants/1',
  )
  expect(screen.getByText('open')).toBeInTheDocument()
})

test('filtering by status and kind updates the list and the URL', async () => {
  stubApi({ ...baseRoutes, '/api/requests': requestsRoute })
  const user = userEvent.setup()
  renderApp('/requests')
  await screen.findByText('Spark')

  await user.selectOptions(screen.getByLabelText('Status'), 'completed')
  await waitFor(() => expect(screen.queryByText('Spark')).toBeNull())
  expect(screen.getByText('Delta Lake')).toBeInTheDocument()
  expect(screen.getByLabelText('current url')).toHaveTextContent('/requests?status=completed')

  await user.selectOptions(screen.getByLabelText('Kind'), 'session')
  expect(await screen.findByText(/No requests match these filters/)).toBeInTheDocument()
  expect(screen.getByLabelText('current url')).toHaveTextContent('kind=session')
})

test('an out-of-range page says so and offers a way back', async () => {
  stubApi({
    ...baseRoutes,
    '/api/requests': (url) =>
      url.searchParams.get('offset') === '100'
        ? jsonResponse(page([], 2, 25, 100))
        : jsonResponse(page(all, 2, 25, 0)),
  })
  const user = userEvent.setup()
  renderApp('/requests?offset=100')
  expect(await screen.findByText(/No results on this page/)).toBeInTheDocument()
  expect(screen.queryByText(/No requests match/)).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Back to first page' }))
  expect(await screen.findByText('Spark')).toBeInTheDocument()
})

test('shows an error message when the API is down', async () => {
  stubApi({ ...baseRoutes, '/api/requests': () => jsonResponse({ detail: 'down' }, 500) })
  renderApp('/requests')
  expect(await screen.findByRole('alert')).toHaveTextContent(/down/)
})
