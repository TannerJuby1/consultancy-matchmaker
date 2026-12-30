import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { baseRoutes, consultant, jsonResponse, page, renderApp, stubApi } from '../test-utils'

afterEach(() => vi.unstubAllGlobals())

const ada = consultant(1, 'Ada Lovelace')
const grace = consultant(2, 'Grace Hopper')

function discoverRoutes(extra: Record<string, () => Response> = {}) {
  return { ...baseRoutes, '/api/consultants': () => jsonResponse(page([ada, grace])), ...extra }
}

test('Request a session on a Discover result opens a dialog with the roadmap text', async () => {
  const { seen } = stubApi(discoverRoutes())
  const user = userEvent.setup()
  renderApp('/discover')
  const button = await screen.findByRole('button', { name: 'Request a session with Ada Lovelace' })
  expect(button).toBeEnabled()
  expect(screen.queryByRole('dialog')).toBeNull()

  await user.click(button)

  const dialog = await screen.findByRole('dialog', { name: 'Request an expert session' })
  expect(within(dialog).getByText('Ask a consultant with the right skill.')).toBeInTheDocument()
  expect(within(dialog).getByText(/coming soon/i)).toBeInTheDocument()
  expect(within(dialog).getByText(/read-only/i)).toBeInTheDocument()
  expect(seen.every((u) => u.pathname.startsWith('/api/'))).toBe(true)
})

test('there is one button per result and each opens only its own dialog', async () => {
  stubApi(discoverRoutes())
  const user = userEvent.setup()
  renderApp('/discover')
  await user.click(
    await screen.findByRole('button', { name: 'Request a session with Grace Hopper' }),
  )
  expect(await screen.findAllByRole('dialog')).toHaveLength(1)
  expect(
    screen.getByRole('button', { name: 'Request a session with Ada Lovelace' }),
  ).toBeInTheDocument()
})

test('Esc closes the dialog and focus returns to the button', async () => {
  stubApi(discoverRoutes())
  const user = userEvent.setup()
  renderApp('/discover')
  const button = await screen.findByRole('button', { name: 'Request a session with Ada Lovelace' })
  await user.click(button)
  await screen.findByRole('dialog')

  await user.keyboard('{Escape}')

  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(button).toHaveFocus()
})

test('the Close button closes the dialog and focus returns to the button', async () => {
  stubApi(discoverRoutes())
  const user = userEvent.setup()
  renderApp('/discover')
  const button = await screen.findByRole('button', { name: 'Request a session with Ada Lovelace' })
  await user.click(button)
  const dialog = await screen.findByRole('dialog')

  await user.click(within(dialog).getByRole('button', { name: 'Close' }))

  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(button).toHaveFocus()
})

test('clicking only opens a dialog: no write request is sent and the page is unchanged', async () => {
  const { fetchMock } = stubApi(discoverRoutes())
  const user = userEvent.setup()
  renderApp('/discover')
  const button = await screen.findByRole('button', { name: 'Request a session with Ada Lovelace' })
  await screen.findByText(/2 consultants/)
  await user.click(button)
  await user.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Close' }))

  const methods = fetchMock.mock.calls.map(([request]) => request.method)
  expect(methods.every((m) => m === 'GET')).toBe(true)
  expect(screen.getByText(/2 consultants/)).toBeInTheDocument()
  expect(screen.getByLabelText('current url')).toHaveTextContent(/^\/discover$/)
})

test('the roadmap is fetched once however many buttons are on the page', async () => {
  const { seen } = stubApi(discoverRoutes())
  renderApp('/discover')
  await screen.findByRole('button', { name: 'Request a session with Grace Hopper' })
  await screen.findByRole('button', { name: 'Request a session with Ada Lovelace' })
  await waitFor(() => expect(seen.filter((u) => u.pathname === '/api/roadmap')).toHaveLength(1))
})

test('if the roadmap cannot be loaded the dialog still says coming soon and read-only', async () => {
  stubApi(discoverRoutes({ '/api/roadmap': () => jsonResponse({ detail: 'nope' }, 500) }))
  const user = userEvent.setup()
  renderApp('/discover')
  await user.click(
    await screen.findByRole('button', { name: 'Request a session with Ada Lovelace' }),
  )
  const dialog = await screen.findByRole('dialog', { name: 'Request a session' })
  expect(within(dialog).getByText(/coming soon/i)).toBeInTheDocument()
  expect(within(dialog).getByText(/read-only/i)).toBeInTheDocument()
})

test('an item id the roadmap does not know falls back to the safe sentence', async () => {
  stubApi(discoverRoutes({ '/api/roadmap': () => jsonResponse({ items: [] }) }))
  const user = userEvent.setup()
  renderApp('/discover')
  await user.click(
    await screen.findByRole('button', { name: 'Request a session with Ada Lovelace' }),
  )
  const dialog = await screen.findByRole('dialog', { name: 'Request a session' })
  expect(within(dialog).getByText(/coming soon/i)).toBeInTheDocument()
})

test('the dialog content exists before it opens, so focus starts on the Close button', async () => {
  stubApi(discoverRoutes())
  const user = userEvent.setup()
  renderApp('/discover')
  await user.click(
    await screen.findByRole('button', { name: 'Request a session with Ada Lovelace' }),
  )
  const dialog = await screen.findByRole('dialog')
  // the test shim records what was in the dialog at the moment showModal() ran
  expect(dialog).toHaveAttribute('data-content-at-open', 'heading+close')
  // a browser focuses the first focusable thing inside; with no content it would be nothing
  expect(within(dialog).getByRole('button', { name: 'Close' })).toHaveFocus()
})
