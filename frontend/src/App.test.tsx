import { render, screen } from '@testing-library/react'
import App from './App'

test('shows the API health status', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ json: async () => ({ status: 'ok' }) }))
  render(<App />)
  expect(await screen.findByText(/API status: ok/)).toBeInTheDocument()
})
