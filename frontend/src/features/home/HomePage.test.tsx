import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { baseRoutes, consultant, jsonResponse, renderApp, stubApi } from '../../test-utils'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

function request(
  id: number,
  status: string,
  skill: string,
  requester: [number, string],
  expert: [number, string],
) {
  return {
    id,
    kind: 'session',
    status,
    created_at: '2026-03-01T10:00:00Z',
    responded_at: null,
    skill: { id: id + 50, name: skill },
    requester: { id: requester[0], name: requester[1] },
    expert: { id: expert[0], name: expert[1] },
  }
}

const ADA: [number, string] = [1, 'Ada Lovelace']
const GRACE: [number, string] = [2, 'Grace Hopper']
const LINUS: [number, string] = [5, 'Linus Torvalds']

function assignment(
  id: number,
  projectId: number,
  project: string,
  client: string,
  role: string,
  start: string,
  end: string,
  pct: number,
) {
  return {
    id,
    role,
    start_date: start,
    end_date: end,
    allocation_pct: pct,
    project: { id: projectId, name: project },
    client: { id: projectId + 100, name: client },
  }
}

// The API says what "today" is; the page must use that, not the browser's clock.
const AS_OF = '2026-06-15'

function profile(overrides: Record<string, unknown> = {}) {
  return {
    consultant: {
      ...consultant(1, 'Ada Lovelace', {
        skills: [
          { skill_id: 1, name: 'Delta Lake', proficiency: 4, years_experience: 3 },
          { skill_id: 2, name: 'Spark', proficiency: 5, years_experience: 7 },
        ],
      }),
      assignments: [
        assignment(
          10,
          7,
          'Lakehouse Migration',
          'Acme Corp',
          'Lead engineer',
          '2026-01-01',
          '2026-12-31',
          60,
        ),
        assignment(11, 8, 'Old Project', 'Beta Inc', 'Analyst', '2026-01-01', '2026-03-01', 40),
        assignment(12, 9, 'Future Work', 'Acme Corp', 'Architect', '2026-09-01', '2027-01-01', 30),
        // a second, overlapping assignment on the same project as #10, and one the browser's
        // real date would call past but as_of calls active
        assignment(
          13,
          7,
          'Lakehouse Migration',
          'Acme Corp',
          'Reviewer',
          '2026-05-01',
          '2026-08-01',
          20,
        ),
      ],
      requests_made: [
        request(100, 'open', 'Spark', ADA, GRACE),
        request(101, 'open', 'Python', ADA, LINUS),
        request(102, 'completed', 'SQL', ADA, GRACE),
      ],
      requests_received: [
        request(200, 'open', 'Delta Lake', LINUS, ADA),
        request(201, 'open', 'Streaming', GRACE, ADA),
        request(202, 'completed', 'Airflow', GRACE, ADA),
      ],
    },
    sent_pending: 2,
    received_pending: 2,
    allocation: {
      as_of: AS_OF,
      current_allocation_pct: 60,
      capacity_pct: 40,
      timeline: [
        { month: '2026-06', allocation_pct: 60 },
        { month: '2026-07', allocation_pct: 60 },
        { month: '2026-08', allocation_pct: 100 },
        { month: '2026-09', allocation_pct: 0 },
      ],
    },
    ...overrides,
  }
}

function homeRoutes(body: unknown = profile()) {
  return { ...baseRoutes, '/api/me/profile': () => jsonResponse(body) }
}

function cells(table: HTMLElement) {
  return within(table)
    .getAllByRole('row')
    .map((row) => Array.from(row.children, (c) => c.textContent))
}

async function loaded() {
  await screen.findByRole('heading', { name: 'Hello, Ada Lovelace' })
}

// Plotted bar heights (px) in category order; zero-height bars are dropped. Recharts draws bars
// after an entry animation, hence the wait.
async function plotted(chart: HTMLElement, count: number) {
  let heights: number[] = []
  await waitFor(
    () => {
      heights = Array.from(chart.querySelectorAll('path.recharts-rectangle'), (p) =>
        Number(p.getAttribute('height')),
      ).filter((h) => h > 0)
      expect(heights).toHaveLength(count)
    },
    { timeout: 4000 },
  )
  return heights
}

test('greets the signed-in consultant by name', async () => {
  stubApi(homeRoutes())
  renderApp('/')
  await loaded()
})

test('five at-a-glance cards show skills, active projects, pending sent, waiting, allocation', async () => {
  stubApi(homeRoutes())
  renderApp('/')
  await loaded()
  const cards = within(screen.getByRole('list', { name: 'At a glance' })).getAllByRole('listitem')
  expect(cards.map((c) => c.textContent)).toEqual([
    'Skills2',
    'Active projects1', // distinct projects: #10 and #13 are both project 7; #12 is upcoming
    'Requests I sent that are pending2',
    'Requests waiting for me2',
    'Current allocation60%40% capacity',
  ])
})

test('My skills lists skill, proficiency and years, with an Update my skills button', async () => {
  stubApi(homeRoutes())
  const user = userEvent.setup()
  renderApp('/')
  await loaded()
  const section = screen.getByRole('region', { name: 'My skills' })
  expect(cells(within(section).getByRole('table'))).toEqual([
    ['Skill', 'Proficiency', 'Years'],
    ['Delta Lake', '4', '3'],
    ['Spark', '5', '7'],
  ])
  await user.click(within(section).getByRole('button', { name: 'Update my skills' }))
  expect(await screen.findByRole('dialog', { name: 'Update my skills' })).toHaveTextContent(
    'Keep proficiency current.',
  )
})

test('My projects shows each assignment and whether it is active or past', async () => {
  stubApi(homeRoutes())
  renderApp('/')
  await loaded()
  const section = screen.getByRole('region', { name: 'My projects' })
  for (const link of within(section).getAllByRole('link', { name: 'Lakehouse Migration' })) {
    expect(link).toHaveAttribute('href', '/projects/7')
  }
  expect(cells(within(section).getByRole('table'))).toEqual([
    ['Project', 'Client', 'Role', 'Dates', 'Allocation', 'Status'],
    [
      'Lakehouse Migration',
      'Acme Corp',
      'Lead engineer',
      '2026-01-01 to 2026-12-31',
      '60%',
      'Active',
    ],
    ['Old Project', 'Beta Inc', 'Analyst', '2026-01-01 to 2026-03-01', '40%', 'Past'],
    ['Future Work', 'Acme Corp', 'Architect', '2026-09-01 to 2027-01-01', '30%', 'Upcoming'],
    ['Lakehouse Migration', 'Acme Corp', 'Reviewer', '2026-05-01 to 2026-08-01', '20%', 'Active'],
  ])
})

test('Requests I sent lists every request I made', async () => {
  stubApi(homeRoutes())
  renderApp('/')
  await loaded()
  const section = screen.getByRole('region', { name: 'Requests I sent' })
  const rows = cells(within(section).getByRole('table'))
  expect(rows).toHaveLength(4)
  expect(rows.map((r) => [r[0], r[2]]).slice(1)).toEqual([
    ['Spark', 'open'],
    ['Python', 'open'],
    ['SQL', 'completed'],
  ])
  expect(within(section).getByRole('link', { name: 'Linus Torvalds' })).toHaveAttribute(
    'href',
    '/consultants/5',
  )
})

test('Requests waiting for me shows only open requests, each with Accept and Decline', async () => {
  const { fetchMock } = stubApi(homeRoutes())
  const user = userEvent.setup()
  renderApp('/')
  await loaded()
  const section = screen.getByRole('region', { name: 'Requests waiting for me' })
  const rows = within(section).getAllByRole('row')
  expect(rows).toHaveLength(3) // header + the two open ones; the completed one is not waiting
  expect(within(section).queryByText('Airflow')).toBeNull()
  expect(within(rows[1]).getByText('Delta Lake')).toBeInTheDocument()
  expect(within(rows[1]).getByRole('link', { name: 'Linus Torvalds' })).toBeInTheDocument()
  expect(within(rows[2]).getByText('Streaming')).toBeInTheDocument()

  for (const name of ['Accept', 'Decline']) {
    const button = within(rows[1]).getByRole('button', {
      name: `${name} Delta Lake request from Linus Torvalds`,
    })
    expect(button).toBeEnabled()
    await user.click(button)
    const dialog = await screen.findByRole('dialog', { name: 'Accept or decline a request' })
    expect(dialog).toHaveTextContent(/coming soon/i)
    expect(dialog).toHaveTextContent('Experts respond to incoming requests.')
    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(button).toHaveFocus()
  }
  // The rows are unchanged and nothing was written.
  expect(within(section).getAllByRole('row')).toHaveLength(3)
  expect(fetchMock.mock.calls.every(([r]) => r.method === 'GET')).toBe(true)
})

test('allocation chart: summary, caption, reference line, plotted values and data table', async () => {
  stubApi(homeRoutes())
  renderApp('/')
  await loaded()
  const section = screen.getByRole('region', { name: 'Allocation over time' })
  const chart = within(section).getByRole('img', {
    name: /Bar chart of allocation by month.*4 months.*2026-06 to 2026-09.*peak 100% in 2026-08/i,
  })
  expect(within(chart).getByText('Full time (100%)')).toBeInTheDocument() // the reference line
  // 60, 60, 100 (September is 0 so it draws no bar): heights follow the values.
  const [june, july, august] = await plotted(chart, 3)
  expect(june / 60).toBeCloseTo(august / 100)
  expect(july).toBeCloseTo(june)
  const caption = within(section).getByText(/Total allocation of all your assignments/i)
  expect(chart.compareDocumentPosition(caption) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  await userEvent.click(within(section).getByText('Show data as a table'))
  expect(cells(within(section).getByRole('table'))).toEqual([
    ['Month', 'Allocation (%)'],
    ['2026-06', '60'],
    ['2026-07', '60'],
    ['2026-08', '100'],
    ['2026-09', '0'],
  ])
})

test('allocation above 100% is plotted to scale and called out', async () => {
  stubApi(
    homeRoutes(
      profile({
        allocation: {
          as_of: AS_OF,
          current_allocation_pct: 150,
          capacity_pct: 0,
          timeline: [
            { month: '2026-06', allocation_pct: 100 },
            { month: '2026-07', allocation_pct: 150 },
          ],
        },
      }),
    ),
  )
  renderApp('/')
  await loaded()
  const chart = screen.getByRole('img', { name: /over 100% in 1 month/i })
  const [full, over] = await plotted(chart, 2)
  expect(over / full).toBeCloseTo(1.5)
  const cards = within(screen.getByRole('list', { name: 'At a glance' })).getAllByRole('listitem')
  expect(cards[4]).toHaveTextContent('150%')
  expect(cards[4]).toHaveTextContent('0% capacity')
})

test('empty sections say so instead of rendering empty tables', async () => {
  stubApi(
    homeRoutes(
      profile({
        consultant: {
          ...consultant(1, 'Ada Lovelace', { skills: [] }),
          assignments: [],
          requests_made: [],
          requests_received: [],
        },
        sent_pending: 0,
        received_pending: 0,
        allocation: { as_of: AS_OF, current_allocation_pct: 0, capacity_pct: 100, timeline: [] },
      }),
    ),
  )
  renderApp('/')
  await loaded()
  expect(screen.getByText('No skills recorded.')).toBeInTheDocument()
  expect(screen.getByText('No projects yet.')).toBeInTheDocument()
  expect(screen.getByText('You have not sent any requests.')).toBeInTheDocument()
  expect(screen.getByText('No requests are waiting for you.')).toBeInTheDocument()
  expect(screen.getByText('No allocation to chart yet.')).toBeInTheDocument()
  expect(screen.queryByRole('table')).toBeNull()
})

test('someone without a consultant profile sees a friendly state, not an error', async () => {
  stubApi(baseRoutes) // baseRoutes answers the profile with the API's "no profile" 404
  renderApp('/')
  expect(
    await screen.findByRole('heading', { name: "You don't have a consultant profile yet" }),
  ).toBeInTheDocument()
  expect(screen.getByText(/consultant roster/i)).toBeInTheDocument()
  expect(screen.queryByRole('alert')).toBeNull()
  expect(screen.queryByRole('list', { name: 'At a glance' })).toBeNull()
  expect(within(screen.getByRole('main')).getByRole('link', { name: 'Discover' })).toHaveAttribute(
    'href',
    '/discover',
  )
})

test('any other 404 is still an error', async () => {
  stubApi({ ...baseRoutes, '/api/me/profile': () => jsonResponse({ detail: 'Not Found' }, 404) })
  renderApp('/')
  expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong: Not Found')
  expect(screen.queryByText(/consultant profile yet/i)).toBeNull()
})

test('a server error shows the error with Try again, which recovers', async () => {
  let down = true
  stubApi({
    ...baseRoutes,
    '/api/me/profile': () =>
      down ? jsonResponse({ detail: 'boom' }, 500) : jsonResponse(profile()),
  })
  renderApp('/')
  expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong: boom')
  down = false
  await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
  await loaded()
})

test('shows loading, then warming up while a 503 is retried, then unavailable', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  stubApi({
    ...baseRoutes,
    '/api/me/profile': () => jsonResponse({ detail: 'Database unavailable' }, 503),
  })
  renderApp('/', { productionRetries: true })
  expect(await screen.findByText(/warming up/i)).toBeInTheDocument()
  await act(async () => {
    await vi.advanceTimersByTimeAsync(10_000)
  })
  expect(screen.getByRole('alert')).toHaveTextContent('The service is unavailable right now.')
  expect(screen.queryByText(/warming up/i)).toBeNull()
})

test('shows a loading message before the profile arrives', async () => {
  stubApi({ ...baseRoutes, '/api/me/profile': () => new Promise<Response>(() => {}) })
  renderApp('/')
  expect(await screen.findByText(/Loading your profile/)).toBeInTheDocument()
})
