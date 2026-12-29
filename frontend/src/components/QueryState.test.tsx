import { QueryClientProvider, onlineManager } from '@tanstack/react-query'
import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { api } from '../api/client'
import { createQueryClient } from '../lib/queryClient'
import { useApiQuery } from '../lib/useApiQuery'
import { jsonResponse, roadmap, stubApi } from '../test-utils'
import { QueryState } from './QueryState'

afterEach(() => {
  onlineManager.setOnline(true)
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

function Harness() {
  const query = useApiQuery(['roadmap'], () => api.GET('/api/roadmap'))
  return (
    <QueryState query={query} what="items">
      {(r) => (
        <ul>
          {r.items.map((i) => (
            <li key={i.id}>{i.title}</li>
          ))}
        </ul>
      )}
    </QueryState>
  )
}

test('stale data plus a failed refetch shows the error, not silently old results', async () => {
  let fail = false
  stubApi({
    '/api/roadmap': () =>
      fail ? jsonResponse({ detail: 'refresh broke' }, 500) : jsonResponse(roadmap),
  })
  const client = createQueryClient({ retry: false })
  render(
    <QueryClientProvider client={client}>
      <Harness />
    </QueryClientProvider>,
  )
  expect(await screen.findByText('Request an expert session')).toBeInTheDocument()

  fail = true
  await act(async () => {
    await client.refetchQueries({ queryKey: ['roadmap'] })
  })

  expect(await screen.findByRole('alert')).toHaveTextContent(/refresh broke/)
  expect(screen.getByText('Request an expert session')).toBeInTheDocument()
})

test('offline with nothing cached says so instead of loading forever, then recovers', async () => {
  onlineManager.setOnline(false)
  stubApi({ '/api/roadmap': () => jsonResponse(roadmap) })
  render(
    <QueryClientProvider client={createQueryClient({ retry: false })}>
      <Harness />
    </QueryClientProvider>,
  )
  expect(await screen.findByText(/You appear to be offline/)).toBeInTheDocument()
  expect(screen.queryByText(/Loading items/)).toBeNull()

  await act(async () => onlineManager.setOnline(true))
  expect(await screen.findByText('Request an expert session')).toBeInTheDocument()
})

test('Try again after an error shows loading, then the warming message after ~4s', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  let calls = 0
  stubApi({
    '/api/roadmap': () => {
      calls += 1
      return calls === 1 ? jsonResponse({ detail: 'boom' }, 500) : new Promise<Response>(() => {})
    },
  })
  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
  render(
    <QueryClientProvider client={createQueryClient({ retry: false })}>
      <Harness />
    </QueryClientProvider>,
  )
  await user.click(await screen.findByRole('button', { name: 'Try again' }))
  expect(await screen.findByText(/Loading items/)).toBeInTheDocument()
  expect(screen.queryByText(/warming up/i)).toBeNull()
  await act(async () => {
    vi.advanceTimersByTime(4500)
  })
  expect(screen.getByText(/warming up/i)).toBeInTheDocument()
})

describe('a 503 that keeps coming back', () => {
  function flakyRoadmap(failures: { left: number }) {
    return stubApi({
      '/api/roadmap': () =>
        failures.left > 0
          ? (failures.left--, jsonResponse({ detail: 'Warehouse unavailable' }, 503))
          : jsonResponse(roadmap),
    })
  }

  test('says warming while retries run, then unavailable with a Try again that recovers', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const failures = { left: 1000 }
    const { fetchMock } = flakyRoadmap(failures)
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    render(
      <QueryClientProvider client={createQueryClient()}>
        <Harness />
      </QueryClientProvider>,
    )

    // First failure, retries still ahead: warming, no error button yet.
    expect(await screen.findByText(/warming up/i)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull()

    // Retries (1s + 2s + 4s backoff) run out: 1 try + 3 retries, then a terminal message.
    await act(async () => {
      await vi.advanceTimersByTimeAsync(10_000)
    })
    expect(fetchMock).toHaveBeenCalledTimes(4)
    expect(screen.getByRole('alert')).toHaveTextContent('The service is unavailable right now.')
    expect(screen.queryByText(/warming up/i)).toBeNull()

    // Still down: Try again retries (warming again), and ends unavailable again.
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(/warming up/i)).toBeInTheDocument()
    await act(async () => {
      await vi.advanceTimersByTimeAsync(10_000)
    })
    expect(screen.getByRole('alert')).toHaveTextContent('The service is unavailable right now.')

    // The service comes back: one click shows the data.
    failures.left = 0
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Request an expert session')).toBeInTheDocument()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  test('with no retries left the first 503 is already the unavailable message', async () => {
    flakyRoadmap({ left: 1 })
    const user = userEvent.setup()
    render(
      <QueryClientProvider client={createQueryClient({ retry: false })}>
        <Harness />
      </QueryClientProvider>,
    )
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'The service is unavailable right now.',
    )
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Request an expert session')).toBeInTheDocument()
  })
})
