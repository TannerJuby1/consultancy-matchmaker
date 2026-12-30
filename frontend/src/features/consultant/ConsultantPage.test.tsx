import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { baseRoutes, consultant, jsonResponse, renderApp, stubApi } from '../../test-utils'

afterEach(() => vi.unstubAllGlobals())

const detail = {
  ...consultant(1, 'Ada Lovelace', {
    skills: [
      { skill_id: 1, name: 'Delta Lake', proficiency: 4, years_experience: 3 },
      { skill_id: 2, name: 'Spark', proficiency: 5, years_experience: 7 },
    ],
  }),
  assignments: [
    {
      id: 10,
      role: 'Lead engineer',
      start_date: '2026-01-05',
      end_date: '2026-06-30',
      allocation_pct: 60,
      project: { id: 7, name: 'Lakehouse Migration' },
      client: { id: 3, name: 'Acme Corp' },
    },
  ],
  requests_made: [
    {
      id: 100,
      kind: 'session',
      status: 'open',
      created_at: '2026-03-01T10:00:00Z',
      responded_at: null,
      skill: { id: 2, name: 'Spark' },
      requester: { id: 1, name: 'Ada Lovelace' },
      expert: { id: 2, name: 'Grace Hopper' },
    },
  ],
  requests_received: [
    {
      id: 101,
      kind: 'review',
      status: 'accepted',
      created_at: '2026-03-02T10:00:00Z',
      responded_at: '2026-03-02T12:00:00Z',
      skill: { id: 1, name: 'Delta Lake' },
      requester: { id: 5, name: 'Linus Torvalds' },
      expert: { id: 1, name: 'Ada Lovelace' },
    },
  ],
}

test('profile shows skills, assignments and requests on both sides', async () => {
  stubApi({ ...baseRoutes, '/api/consultants/1': () => jsonResponse(detail) })
  renderApp('/consultants/1')
  await screen.findByRole('heading', { name: 'Ada Lovelace' })

  const skills = screen.getByRole('region', { name: 'Skills' })
  expect(within(skills).getByText('Delta Lake')).toBeInTheDocument()
  expect(within(skills).getByText('Spark')).toBeInTheDocument()
  expect(within(skills).getByText(/7 yrs/)).toBeInTheDocument()

  const assignments = screen.getByRole('region', { name: 'Assignments' })
  expect(within(assignments).getByRole('link', { name: 'Lakehouse Migration' })).toHaveAttribute(
    'href',
    '/projects/7',
  )
  expect(within(assignments).getByText('Acme Corp')).toBeInTheDocument()
  expect(within(assignments).getByText(/2026-01-05/)).toBeInTheDocument()
  expect(within(assignments).getByText(/60%/)).toBeInTheDocument()

  const made = screen.getByRole('region', { name: 'Requests made' })
  expect(within(made).getByRole('link', { name: 'Grace Hopper' })).toHaveAttribute(
    'href',
    '/consultants/2',
  )
  expect(within(made).getByText('open')).toBeInTheDocument()
  const received = screen.getByRole('region', { name: 'Requests received' })
  expect(within(received).getByRole('link', { name: 'Linus Torvalds' })).toBeInTheDocument()
  expect(within(received).getByText('accepted')).toBeInTheDocument()
})

test('empty sections say so instead of rendering nothing', async () => {
  stubApi({
    ...baseRoutes,
    '/api/consultants/1': () =>
      jsonResponse({ ...detail, assignments: [], requests_made: [], requests_received: [] }),
  })
  renderApp('/consultants/1')
  await screen.findByRole('heading', { name: 'Ada Lovelace' })
  expect(screen.getByText('No assignments.')).toBeInTheDocument()
  expect(screen.getByText('No requests made.')).toBeInTheDocument()
  expect(screen.getByText('No requests received.')).toBeInTheDocument()
})

test('an unknown consultant shows the API message', async () => {
  stubApi({
    ...baseRoutes,
    '/api/consultants/99': () => jsonResponse({ detail: 'Consultant not found' }, 404),
  })
  renderApp('/consultants/99')
  expect(await screen.findByRole('alert')).toHaveTextContent('Consultant not found')
})

test('the profile has a Request a session button that only opens the coming-soon dialog', async () => {
  const { fetchMock } = stubApi({ ...baseRoutes, '/api/consultants/1': () => jsonResponse(detail) })
  const user = userEvent.setup()
  renderApp('/consultants/1')
  await screen.findByRole('heading', { name: 'Ada Lovelace' })

  await user.click(screen.getByRole('button', { name: 'Request a session with Ada Lovelace' }))

  const dialog = await screen.findByRole('dialog', { name: 'Request an expert session' })
  expect(within(dialog).getByText(/coming soon/i)).toBeInTheDocument()
  expect(fetchMock.mock.calls.every(([request]) => request.method === 'GET')).toBe(true)
})
