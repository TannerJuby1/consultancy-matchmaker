import { QueryClient, type DefaultOptions } from '@tanstack/react-query'
import { ApiError } from './useApiQuery'

const MAX_WARMING_RETRIES = 3
const MAX_NETWORK_RETRIES = 1

// A 503 means the database is waking up, so a few backed-off retries usually heal it. A network
// failure gets one quick retry (a dead API should show an error within ~2s). Client errors like
// 404/422 and server errors never retry. Nothing retries forever.
export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (error instanceof ApiError) return error.status === 503 && failureCount < MAX_WARMING_RETRIES
  return failureCount < MAX_NETWORK_RETRIES
}

export function retryDelay(failureCount: number, error: unknown): number {
  if (error instanceof ApiError) return Math.min(1000 * 2 ** failureCount, 5000)
  return 300
}

export function createQueryClient(overrides: DefaultOptions['queries'] = {}) {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: shouldRetry,
        retryDelay,
        refetchOnWindowFocus: false,
        ...overrides,
      },
    },
  })
}
