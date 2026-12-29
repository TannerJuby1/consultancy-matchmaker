import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { baseRoutes, jsonResponse, page, renderApp, stubApi } from '../../test-utils'

afterEach(() => vi.unstubAllGlobals())

const project = {
  id: 7,
  name: 'Lakehouse Migration',
  client: { id: 3, name: 'Acme Corp' },
  team_size: 2,
}

test('lists projects with client and team size and links to the detail', async () => {
  stubApi({ ...baseRoutes, '/api/projects': () => jsonResponse(page([project])) })
  renderApp('/projects')
  const link = await screen.findByRole('link', { name: 'Lakehouse Migration' })
  expect(link).toHaveAttribute('href', '/projects/7')
  const row = screen.getByRole('row', { name: /Lakehouse Migration/ })
  expect(within(row).getByText('Acme Corp')).toBeInTheDocument()
  expect(within(row).getByText('2')).toBeInTheDocument()
})

test('an out-of-range page says so and offers a way back, not "No projects yet"', async () => {
  const { seen } = stubApi({
    ...baseRoutes,
    '/api/projects': (url) =>
      url.searchParams.get('offset') === '100'
        ? jsonResponse(page([], 3, 25, 100))
        : jsonResponse(page([project], 3, 25, 0)),
  })
  const user = userEvent.setup()
  renderApp('/projects?offset=100')
  expect(await screen.findByText(/No results on this page/)).toBeInTheDocument()
  expect(screen.queryByText(/No projects yet/)).toBeNull()
  expect(screen.getByRole('navigation', { name: 'Pages' })).toBeInTheDocument()

  await user.click(screen.getByRole('button', { name: 'Back to first page' }))
  expect(await screen.findByRole('link', { name: 'Lakehouse Migration' })).toBeInTheDocument()
  expect(screen.getByLabelText('current url')).toHaveTextContent(/^\/projects$/)
  expect(seen.at(-1)?.searchParams.get('offset')).toBe('0')
})

test('empty project list shows a message', async () => {
  stubApi({ ...baseRoutes, '/api/projects': () => jsonResponse(page([])) })
  renderApp('/projects')
  expect(await screen.findByText(/No projects/)).toBeInTheDocument()
})

test('project list shows an error message when the API fails', async () => {
  stubApi({ ...baseRoutes, '/api/projects': () => jsonResponse({ detail: 'nope' }, 500) })
  renderApp('/projects')
  expect(await screen.findByRole('alert')).toHaveTextContent(/nope/)
})

test('project detail shows the client and the team with their assignments', async () => {
  stubApi({
    ...baseRoutes,
    '/api/projects/7': () =>
      jsonResponse({
        ...project,
        assignments: [
          {
            id: 10,
            role: 'Lead engineer',
            start_date: '2026-01-05',
            end_date: '2026-06-30',
            allocation_pct: 60,
            consultant: { id: 1, name: 'Ada Lovelace' },
          },
        ],
      }),
  })
  renderApp('/projects/7')
  await screen.findByRole('heading', { name: 'Lakehouse Migration' })
  expect(screen.getByText(/Acme Corp/)).toBeInTheDocument()
  const team = screen.getByRole('region', { name: 'Team' })
  expect(within(team).getByRole('link', { name: 'Ada Lovelace' })).toHaveAttribute(
    'href',
    '/consultants/1',
  )
  expect(within(team).getByText('Lead engineer')).toBeInTheDocument()
  expect(within(team).getByText(/60%/)).toBeInTheDocument()
})

test('navigating from the list opens the detail page', async () => {
  stubApi({
    ...baseRoutes,
    '/api/projects': () => jsonResponse(page([project])),
    '/api/projects/7': () => jsonResponse({ ...project, assignments: [] }),
  })
  const user = userEvent.setup()
  renderApp('/projects')
  await user.click(await screen.findByRole('link', { name: 'Lakehouse Migration' }))
  expect(await screen.findByRole('region', { name: 'Team' })).toBeInTheDocument()
  expect(screen.getByText('No assignments.')).toBeInTheDocument()
})
