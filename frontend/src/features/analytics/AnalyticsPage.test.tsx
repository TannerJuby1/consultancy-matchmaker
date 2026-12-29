import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { baseRoutes, jsonResponse, renderApp, stubApi } from '../../test-utils'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

const coverage = {
  items: [
    { skill: 'Delta Lake', office: 'India', consultant_count: 2, avg_proficiency: 3.5 },
    { skill: 'Delta Lake', office: 'US', consultant_count: 4, avg_proficiency: 4.25 },
    { skill: 'Spark', office: 'US', consultant_count: 3, avg_proficiency: 3 },
  ],
}

const demandSupply = {
  items: [
    { skill: 'Spark', request_count: 20, supply_count: 3 },
    { skill: 'Delta Lake', request_count: 5, supply_count: 8 },
  ],
}

const collabFlow = {
  items: [
    { requester_office: 'India', expert_office: 'US', status: 'completed', request_count: 2 },
    { requester_office: 'US', expert_office: 'India', status: 'open', request_count: 3 },
    { requester_office: 'US', expert_office: 'India', status: 'completed', request_count: 4 },
  ],
}

const analyticsRoutes = {
  ...baseRoutes,
  '/api/analytics/skill-coverage': () => jsonResponse(coverage),
  '/api/analytics/demand-supply': () => jsonResponse(demandSupply),
  '/api/analytics/collab-flow': () => jsonResponse(collabFlow),
}

async function openTable(section: HTMLElement) {
  await userEvent.click(within(section).getByText('Show data as a table'))
  return within(section).getByRole('table')
}

// Plotted bar heights (px) for one series, in category order. Bars carry the series name, so a
// chart wired to the wrong field draws different heights and fails the proportions below.
async function plotted(chart: HTMLElement, series: string, count: number) {
  let heights: number[] = []
  await waitFor(
    () => {
      heights = Array.from(
        chart.querySelectorAll(`path.recharts-rectangle[name="${series}"]`),
        (p) => Number(p.getAttribute('height')),
      ).filter((h) => h > 0)
      expect(heights).toHaveLength(count)
    },
    { timeout: 4000 },
  ) // recharts draws bars after its entry animation
  return heights
}

function expectCaptionBelowChart(section: HTMLElement, caption: RegExp) {
  const chart = within(section).getByRole('img')
  const text = within(section).getByText(caption)
  expect(chart.compareDocumentPosition(text) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
}

function cells(table: HTMLElement) {
  return within(table)
    .getAllByRole('row')
    .map((row) => Array.from(row.children, (c) => c.textContent))
}

test('skill coverage chart: caption, summary and the numbers per skill and office', async () => {
  stubApi(analyticsRoutes)
  renderApp('/analytics')
  const section = await screen.findByRole('region', { name: 'Skill coverage by office' })
  expect(
    await within(section).findByText(
      /Consultants who list each skill, by office.*location means office/i,
    ),
  ).toBeInTheDocument()
  expect(
    await within(section).findByRole('img', {
      name: /Grouped bar chart.*3 skill-office groups.*Delta Lake has the most consultants \(6\)/i,
    }),
  ).toBeInTheDocument()
  const chart = within(section).getByRole('img')
  expect(within(chart).getByText('US')).toBeInTheDocument() // legend: one series per office
  expect(within(chart).getByText('India')).toBeInTheDocument()
  expect(within(chart).getByText('Delta Lake')).toBeInTheDocument() // x axis category
  // US: Delta Lake 4, Spark 3. India: Delta Lake 2 (Spark has none, so no bar).
  const us = await plotted(chart, 'US', 2)
  const india = await plotted(chart, 'India', 1)
  expect(us[0] / 4).toBeCloseTo(us[1] / 3)
  expect(india[0] / 2).toBeCloseTo(us[0] / 4)
  expectCaptionBelowChart(section, /Consultants who list each skill/)
  expect(cells(await openTable(section))).toEqual([
    ['Skill', 'US', 'India'],
    ['Delta Lake', '4', '2'],
    ['Spark', '3', '0'],
  ])
})

test('demand vs supply chart: caption, summary and request vs supply counts', async () => {
  stubApi(analyticsRoutes)
  renderApp('/analytics')
  const section = await screen.findByRole('region', { name: 'Demand vs supply by skill' })
  expect(
    await within(section).findByText(
      /Demand is every request for a skill; supply is consultants with proficiency 3 or higher/i,
    ),
  ).toBeInTheDocument()
  expect(
    await within(section).findByRole('img', {
      name: /Bar chart.*2 skills.*Biggest shortfall: Spark, 20 requests for 3 consultants/i,
    }),
  ).toBeInTheDocument()
  const chart = within(section).getByRole('img')
  expect(within(chart).getByText('Requests')).toBeInTheDocument() // legend
  expect(within(chart).getByText('Supply')).toBeInTheDocument()
  // Spark: 20 requests vs 3 supply. Delta Lake: 5 requests vs 8 supply.
  const requests = await plotted(chart, 'Requests', 2)
  const supply = await plotted(chart, 'Supply', 2)
  expect(requests[0] / 20).toBeCloseTo(requests[1] / 5)
  expect(supply[0] / 3).toBeCloseTo(requests[0] / 20)
  expect(supply[1] / 8).toBeCloseTo(requests[0] / 20)
  expectCaptionBelowChart(section, /Demand is every request/)
  expect(cells(await openTable(section))).toEqual([
    ['Skill', 'Requests', 'Supply'],
    ['Spark', '20', '3'],
    ['Delta Lake', '5', '8'],
  ])
})

test('collaboration flow chart: caption, summary and counts per office pair and status', async () => {
  stubApi(analyticsRoutes)
  renderApp('/analytics')
  const section = await screen.findByRole('region', { name: 'Collaboration flow between offices' })
  expect(
    await within(section).findByText(
      /Requests from the requester's office to the expert's office/i,
    ),
  ).toBeInTheDocument()
  expect(
    await within(section).findByRole('img', {
      name: /Stacked bar chart.*9 requests.*2 office pairs.*US to India has the most \(7\)/i,
    }),
  ).toBeInTheDocument()
  const chart = within(section).getByRole('img')
  for (const status of ['open', 'accepted', 'completed', 'declined']) {
    expect(within(chart).getByText(status)).toBeInTheDocument() // legend: one segment per status
  }
  expect(within(chart).getByText('US to India')).toBeInTheDocument() // x axis category
  // completed: India to US 2, US to India 4. open: US to India 3. accepted/declined: none.
  const completed = await plotted(chart, 'completed', 2)
  const open = await plotted(chart, 'open', 1)
  expect(completed[0] / 2).toBeCloseTo(completed[1] / 4)
  expect(open[0] / 3).toBeCloseTo(completed[1] / 4)
  expectCaptionBelowChart(section, /Requests from the requester's office/)
  expect(cells(await openTable(section))).toEqual([
    ['Requester to expert', 'open', 'accepted', 'completed', 'declined'],
    ['India to US', '0', '0', '2', '0'],
    ['US to India', '3', '0', '4', '0'],
  ])
})

test('empty gold tables show an empty message per chart, not a blank chart', async () => {
  stubApi({
    ...baseRoutes,
    '/api/analytics/skill-coverage': () => jsonResponse({ items: [] }),
    '/api/analytics/demand-supply': () => jsonResponse({ items: [] }),
    '/api/analytics/collab-flow': () => jsonResponse({ items: [] }),
  })
  renderApp('/analytics')
  await waitFor(() => expect(screen.getAllByText(/No analytics data yet/)).toHaveLength(3))
  expect(screen.queryByRole('img')).toBeNull()
})

test('shows a loading message while a chart is still loading', async () => {
  stubApi({ ...analyticsRoutes, '/api/analytics/demand-supply': () => new Promise(() => {}) })
  renderApp('/analytics')
  const section = await screen.findByRole('region', { name: 'Demand vs supply by skill' })
  expect(within(section).getByText(/Loading demand and supply/)).toBeInTheDocument()
})

test('one failing chart shows an error with a retry while the others still render', async () => {
  const { seen } = stubApi({
    ...analyticsRoutes,
    '/api/analytics/collab-flow': () => jsonResponse({ detail: 'Boom' }, 500),
  })
  renderApp('/analytics')
  const failed = await screen.findByRole('region', { name: 'Collaboration flow between offices' })
  expect(await within(failed).findByRole('alert')).toHaveTextContent('Boom')
  expect(within(failed).queryByRole('img')).toBeNull()
  expect(
    await screen.findByRole('img', { name: /Grouped bar chart.*Delta Lake/i }),
  ).toBeInTheDocument()
  await userEvent.click(within(failed).getByRole('button', { name: 'Try again' }))
  expect(seen.filter((u) => u.pathname === '/api/analytics/collab-flow')).toHaveLength(2)
})

test('a warehouse 503 shows warming while retried, then unavailable, then recovers on Try again', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  let down = true
  stubApi({
    ...analyticsRoutes,
    '/api/analytics/skill-coverage': () =>
      down ? jsonResponse({ detail: 'Warehouse unavailable' }, 503) : jsonResponse(coverage),
  })
  renderApp('/analytics', { productionRetries: true })
  const section = await screen.findByRole('region', { name: 'Skill coverage by office' })
  expect(await within(section).findByText(/warming up/i)).toBeInTheDocument()
  expect(within(section).queryByRole('img')).toBeNull()
  await act(async () => {
    await vi.advanceTimersByTimeAsync(10_000)
  })
  expect(within(section).getByRole('alert')).toHaveTextContent(
    'The service is unavailable right now.',
  )
  expect(within(section).queryByText(/warming up/i)).toBeNull()
  // The other charts are unaffected.
  expect(screen.getAllByRole('img')).toHaveLength(2)

  down = false
  await userEvent.click(within(section).getByRole('button', { name: 'Try again' }))
  expect(await within(section).findByRole('img')).toBeInTheDocument()
})

test('the Analytics nav link opens the page, and the roadmap panel stays', async () => {
  stubApi(analyticsRoutes)
  renderApp('/')
  const nav = await screen.findByRole('navigation')
  const link = within(nav).getByRole('link', { name: 'Analytics' })
  expect(link).toHaveAttribute('href', '/analytics')
  await userEvent.click(link)
  expect(await screen.findByRole('heading', { name: 'Analytics' })).toBeInTheDocument()
  expect(screen.getByLabelText('current url')).toHaveTextContent('/analytics')
  expect(screen.getByRole('complementary', { name: /roadmap/i })).toBeInTheDocument()
})

test('deep link /analytics renders all three charts', async () => {
  stubApi(analyticsRoutes)
  renderApp('/analytics')
  await waitFor(() => expect(screen.getAllByRole('img')).toHaveLength(3))
})
