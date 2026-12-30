import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import {
  baseRoutes,
  consultant,
  jsonResponse,
  page,
  renderApp,
  skills,
  stubApi,
} from '../../test-utils'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

const ada = consultant(1, 'Ada Lovelace')
const grace = consultant(2, 'Grace Hopper', {
  skills: [{ skill_id: 2, name: 'Spark', proficiency: 5, years_experience: 8 }],
})

// A fake backend that really filters, so a test only passes if the right query reached the API.
function consultantsRoute(url: URL) {
  const skill = url.searchParams.get('skill')
  const all = [ada, grace]
  const items = skill ? all.filter((c) => c.skills.some((s) => s.name === skill)) : all
  return jsonResponse(page(items))
}

function lastConsultantsCall(seen: URL[]) {
  return seen.filter((u) => u.pathname === '/api/consultants').at(-1)
}

test('lists consultants with their skills and links to the profile', async () => {
  stubApi({ ...baseRoutes, '/api/consultants': consultantsRoute })
  renderApp('/discover')
  const link = await screen.findByRole('link', { name: 'Ada Lovelace' })
  expect(link).toHaveAttribute('href', '/consultants/1')
  expect(screen.getByRole('link', { name: 'Grace Hopper' })).toBeInTheDocument()
  expect(screen.getByText(/2 consultants/)).toBeInTheDocument()
})

test('choosing a skill and minimum proficiency filters the results and the URL', async () => {
  const { seen } = stubApi({ ...baseRoutes, '/api/consultants': consultantsRoute })
  const user = userEvent.setup()
  renderApp('/discover')
  await screen.findByRole('link', { name: 'Grace Hopper' })

  await user.selectOptions(await screen.findByLabelText('Skill'), 'Delta Lake')
  await user.selectOptions(screen.getByLabelText('Min proficiency'), '4')

  await waitFor(() => expect(screen.queryByRole('link', { name: 'Grace Hopper' })).toBeNull())
  expect(screen.getByRole('link', { name: 'Ada Lovelace' })).toBeInTheDocument()
  const url = new URL(screen.getByLabelText('current url').textContent ?? '', 'http://x')
  expect(url.searchParams.get('skill')).toBe('Delta Lake')
  expect(url.searchParams.get('min_proficiency')).toBe('4')
  expect(lastConsultantsCall(seen)?.searchParams.get('skill')).toBe('Delta Lake')
  expect(lastConsultantsCall(seen)?.searchParams.get('min_proficiency')).toBe('4')
})

test('location, availability and text search are sent to the API', async () => {
  const { seen } = stubApi({ ...baseRoutes, '/api/consultants': consultantsRoute })
  const user = userEvent.setup()
  renderApp('/discover')
  await screen.findByRole('link', { name: 'Ada Lovelace' })

  await user.selectOptions(screen.getByLabelText('Location'), 'India')
  await user.selectOptions(screen.getByLabelText('Availability'), 'Available')
  await user.type(screen.getByLabelText('Search'), 'ada{Enter}')

  await waitFor(() => {
    const last = lastConsultantsCall(seen)
    expect(last?.searchParams.get('location')).toBe('India')
    expect(last?.searchParams.get('available')).toBe('true')
    expect(last?.searchParams.get('q')).toBe('ada')
  })
})

test('filters in the URL are applied on first load (shareable link)', async () => {
  const { seen } = stubApi({ ...baseRoutes, '/api/consultants': consultantsRoute })
  renderApp('/discover?skill=Spark&min_proficiency=4')
  await screen.findByRole('link', { name: 'Grace Hopper' })
  expect(screen.queryByRole('link', { name: 'Ada Lovelace' })).toBeNull()
  expect(screen.getByLabelText('Min proficiency')).toHaveValue('4')
  expect(lastConsultantsCall(seen)?.searchParams.get('skill')).toBe('Spark')
})

test('shows a clear empty message when nothing matches', async () => {
  stubApi({ ...baseRoutes, '/api/consultants': () => jsonResponse(page([])) })
  renderApp('/discover?skill=Spark')
  expect(await screen.findByText(/No consultants match these filters/)).toBeInTheDocument()
})

test('shows a readable error, not a blank page, when the API fails', async () => {
  stubApi({
    ...baseRoutes,
    '/api/consultants': () => jsonResponse({ detail: 'Query exploded' }, 500),
  })
  renderApp('/discover')
  const alert = await screen.findByRole('alert')
  expect(alert).toHaveTextContent(/Something went wrong/)
  expect(alert).toHaveTextContent(/Query exploded/)
})

test('shows an error when the network is down', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('network down')))
  renderApp('/discover')
  const results = screen.getByRole('region', { name: 'Results' })
  expect(await within(results).findByRole('alert')).toHaveTextContent(/Could not reach the API/)
})

test('shows a loading state while the request is pending', async () => {
  stubApi({ ...baseRoutes, '/api/consultants': () => new Promise<Response>(() => {}) })
  renderApp('/discover')
  expect(await screen.findByText(/Loading consultants/)).toBeInTheDocument()
  expect(screen.queryByText(/warming up/i)).toBeNull()
})

test('a 503 shows warming up while retried, then unavailable with a working Try again', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  let down = true
  stubApi({
    ...baseRoutes,
    '/api/consultants': () =>
      down ? jsonResponse({ detail: 'Database unavailable' }, 503) : jsonResponse(page([ada])),
  })
  renderApp('/discover', { productionRetries: true })
  const results = await screen.findByRole('region', { name: 'Results' })
  expect(await within(results).findByText(/warming up/i)).toBeInTheDocument()
  await act(async () => {
    await vi.advanceTimersByTimeAsync(10_000)
  })
  expect(within(results).getByRole('alert')).toHaveTextContent(
    'The service is unavailable right now.',
  )
  expect(within(results).queryByText(/warming up/i)).toBeNull()

  down = false
  await userEvent.click(within(results).getByRole('button', { name: 'Try again' }))
  expect(await screen.findByRole('link', { name: 'Ada Lovelace' })).toBeInTheDocument()
})

test('a request pending over 4 seconds shows the warming-up message', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  stubApi({ ...baseRoutes, '/api/consultants': () => new Promise<Response>(() => {}) })
  renderApp('/discover')
  expect(await screen.findByText(/Loading consultants/)).toBeInTheDocument()
  expect(screen.queryByText(/warming up/i)).toBeNull()
  await act(async () => {
    vi.advanceTimersByTime(4500)
  })
  expect(screen.getByText(/warming up/i)).toBeInTheDocument()
})

test('Next asks for the next offset and Previous goes back', async () => {
  const { seen } = stubApi({
    ...baseRoutes,
    '/api/consultants': (url) =>
      jsonResponse(page([ada], 30, 25, Number(url.searchParams.get('offset') ?? 0))),
  })
  const user = userEvent.setup()
  renderApp('/discover')
  await screen.findByRole('link', { name: 'Ada Lovelace' })
  expect(screen.getByRole('button', { name: 'Previous' })).toBeDisabled()

  await user.click(screen.getByRole('button', { name: 'Next' }))
  await waitFor(() => expect(lastConsultantsCall(seen)?.searchParams.get('offset')).toBe('25'))
  expect(await screen.findByText(/26-30 of 30/)).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled()
  await user.click(screen.getByRole('button', { name: 'Previous' }))
  await screen.findByText(/1-25 of 30/)
})

test('available=false from a shared link is honored (fully booked)', async () => {
  const { seen } = stubApi({ ...baseRoutes, '/api/consultants': consultantsRoute })
  renderApp('/discover?available=false')
  await screen.findByRole('link', { name: 'Ada Lovelace' })
  expect(screen.getByLabelText('Availability')).toHaveValue('false')
  expect(lastConsultantsCall(seen)?.searchParams.get('available')).toBe('false')
})

test('a dead API errors after exactly one quick retry (production query defaults)', async () => {
  const { fetchMock } = stubApi({
    ...baseRoutes,
    '/api/consultants': () => Promise.reject(new TypeError('network down')),
  })
  const consultantCalls = () =>
    fetchMock.mock.calls.filter(([r]) => new URL(r.url).pathname === '/api/consultants').length
  renderApp('/discover', { productionRetries: true })
  const results = screen.getByRole('region', { name: 'Results' })
  expect(await within(results).findByRole('alert', {}, { timeout: 2000 })).toBeInTheDocument()
  expect(consultantCalls()).toBe(2) // the first try plus one retry
  await new Promise((resolve) => setTimeout(resolve, 600))
  expect(consultantCalls()).toBe(2) // and no further attempts
})

test('a failed refresh of the skill list keeps the dropdown and says it could not refresh', async () => {
  let failSkills = false
  stubApi({
    ...baseRoutes,
    '/api/skills': () =>
      failSkills ? jsonResponse({ detail: 'down' }, 500) : jsonResponse(skills),
    '/api/consultants': consultantsRoute,
  })
  const { client } = renderApp('/discover')
  expect(await screen.findByRole('option', { name: 'Spark' })).toBeInTheDocument()

  failSkills = true
  await act(async () => {
    await client.refetchQueries({ queryKey: ['skills'] })
  })

  expect(await screen.findByText(/Could not refresh/)).toBeInTheDocument()
  expect(screen.getByRole('option', { name: 'Spark' })).toBeInTheDocument()
})

describe('skills dropdown status', () => {
  test('shows an error beside the control while consultants still load', async () => {
    stubApi({
      ...baseRoutes,
      '/api/skills': () => jsonResponse({ detail: 'skills broke' }, 500),
      '/api/consultants': consultantsRoute,
    })
    renderApp('/discover')
    expect(await screen.findByText(/Skills unavailable: skills broke/)).toBeInTheDocument()
    expect(await screen.findByRole('link', { name: 'Ada Lovelace' })).toBeInTheDocument()
  })

  test('shows loading while skills are pending', async () => {
    stubApi({
      ...baseRoutes,
      '/api/skills': () => new Promise<Response>(() => {}),
      '/api/consultants': consultantsRoute,
    })
    renderApp('/discover')
    expect(await screen.findByText(/Loading skills/)).toBeInTheDocument()
    expect(await screen.findByRole('link', { name: 'Ada Lovelace' })).toBeInTheDocument()
  })

  test('shows waking up while 503s are retried, then skills unavailable', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    stubApi({
      ...baseRoutes,
      '/api/skills': () => jsonResponse({ detail: 'Database unavailable' }, 503),
      '/api/consultants': consultantsRoute,
    })
    renderApp('/discover', { productionRetries: true })
    expect(await screen.findByText(/Skills are waking up/)).toBeInTheDocument()
    await act(async () => {
      await vi.advanceTimersByTimeAsync(10_000)
    })
    expect(screen.getByText(/Skills unavailable: Database unavailable/)).toBeInTheDocument()
    expect(screen.queryByText(/Skills are waking up/)).toBeNull()
  })

  test('shows No skills when the list is empty', async () => {
    stubApi({
      ...baseRoutes,
      '/api/skills': () => jsonResponse(page([], 0, 100, 0)),
      '/api/consultants': consultantsRoute,
    })
    renderApp('/discover')
    expect(await screen.findByText('No skills')).toBeInTheDocument()
  })
})

test('an out-of-range page says so, keeps paging visible and can go back to page one', async () => {
  const { seen } = stubApi({
    ...baseRoutes,
    '/api/consultants': (url) =>
      url.searchParams.get('offset') === '100'
        ? jsonResponse(page([], 30, 25, 100))
        : jsonResponse(page([ada], 30, 25, 0)),
  })
  const user = userEvent.setup()
  renderApp('/discover?offset=100')
  expect(await screen.findByText(/No results on this page/)).toBeInTheDocument()
  expect(screen.queryByText(/No consultants match/)).toBeNull()
  expect(screen.getByRole('navigation', { name: 'Pages' })).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Back to first page' }))
  expect(await screen.findByRole('link', { name: 'Ada Lovelace' })).toBeInTheDocument()
  expect(lastConsultantsCall(seen)?.searchParams.get('offset')).toBe('0')
  expect(screen.getByLabelText('current url')).toHaveTextContent(/^\/discover$/)
})

test('the warming timer restarts for each new filter request', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  stubApi({ ...baseRoutes, '/api/consultants': () => new Promise<Response>(() => {}) })
  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
  renderApp('/discover')
  expect(await screen.findByText(/Loading consultants/)).toBeInTheDocument()
  await act(async () => {
    vi.advanceTimersByTime(3000)
  })
  await user.selectOptions(await screen.findByLabelText('Skill'), 'Delta Lake')
  await act(async () => {
    vi.advanceTimersByTime(2000)
  })
  // 5s since the first request, but only 2s since the current one.
  expect(screen.queryByText(/warming up/i)).toBeNull()
  await act(async () => {
    vi.advanceTimersByTime(2500)
  })
  expect(screen.getByText(/warming up/i)).toBeInTheDocument()
})

test('Back from a profile keeps the filters', async () => {
  stubApi({
    ...baseRoutes,
    '/api/consultants': consultantsRoute,
    '/api/consultants/1': () =>
      jsonResponse({ ...ada, assignments: [], requests_made: [], requests_received: [] }),
  })
  const user = userEvent.setup()
  renderApp('/discover')
  await screen.findByRole('link', { name: 'Grace Hopper' })
  await user.selectOptions(await screen.findByLabelText('Skill'), 'Delta Lake')
  await user.click(await screen.findByRole('link', { name: 'Ada Lovelace' }))
  await screen.findByRole('heading', { name: 'Ada Lovelace' })
  expect(screen.getByLabelText('current url')).toHaveTextContent('/consultants/1')

  await user.click(screen.getByRole('button', { name: 'history back' }))

  expect(await screen.findByLabelText('Skill')).toHaveValue('Delta Lake')
  expect(screen.getByLabelText('current url')).toHaveTextContent('/discover?skill=Delta+Lake')
  await screen.findByRole('link', { name: 'Ada Lovelace' })
  expect(screen.queryByRole('link', { name: 'Grace Hopper' })).toBeNull()
})

test('Back from a profile returns to /discover with the filters, not to Home', async () => {
  stubApi({
    ...baseRoutes,
    '/api/consultants': consultantsRoute,
    '/api/consultants/1': () =>
      jsonResponse({ ...ada, assignments: [], requests_made: [], requests_received: [] }),
  })
  const user = userEvent.setup()
  renderApp('/discover?skill=Delta+Lake')
  await user.click(await screen.findByRole('link', { name: 'Ada Lovelace' }))
  await screen.findByRole('heading', { name: 'Ada Lovelace' })
  await user.click(screen.getByRole('button', { name: 'history back' }))
  expect(await screen.findByRole('heading', { name: 'Discover consultants' })).toBeInTheDocument()
  expect(screen.getByLabelText('current url')).toHaveTextContent('/discover?skill=Delta+Lake')
})
