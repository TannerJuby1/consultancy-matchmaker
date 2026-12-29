import { useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

// A request still pending after this long is probably waiting on the database to wake up.
export const SLOW_MS = 4000

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// What every openapi-fetch call resolves to, reduced to the parts we use.
type ClientResult<T> = { data?: T; error?: unknown; response: Response }

function detailOf(error: unknown): string | undefined {
  if (typeof error === 'object' && error !== null && 'detail' in error) {
    return typeof error.detail === 'string' ? error.detail : undefined
  }
  return undefined
}

export function isWarmingError(error: unknown): boolean {
  return error instanceof ApiError && error.status === 503
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message
  return 'Could not reach the API. Check your connection and try again.'
}

/**
 * Wraps one typed-client call in TanStack Query. The client's `{ data, error }` result becomes
 * either the data or a thrown ApiError, so components only deal with query states.
 * `warming` is true when the API said the database is unavailable (503) or the first load has
 * taken over SLOW_MS: the database scales to zero and needs a few seconds to wake up.
 */
export type ApiQuery<T> = ReturnType<typeof useApiQuery<T>>

export function useApiQuery<T>(key: readonly unknown[], call: () => Promise<ClientResult<T>>) {
  const query = useQuery({
    queryKey: key,
    queryFn: async () => {
      const { data, error, response } = await call()
      if (data === undefined) {
        throw new ApiError(
          response.status,
          detailOf(error) ?? `Request failed (HTTP ${response.status})`,
        )
      }
      return data
    },
  })

  // The timer belongs to one request: the token changes with the query key, with every retry
  // attempt (failureCount) and with every settled result, so a new filter, an automatic retry or
  // a manual "Try again" each get a fresh 4 seconds.
  const token = `${JSON.stringify(key)}|${query.failureCount}|${query.dataUpdatedAt}|${query.errorUpdatedAt}`
  const [slowToken, setSlowToken] = useState('')
  const fetching = query.isFetching
  useEffect(() => {
    if (!fetching) return
    const timer = setTimeout(() => setSlowToken(token), SLOW_MS)
    return () => clearTimeout(timer)
  }, [fetching, token])
  const slow = fetching && slowToken === token

  // While TanStack retries a 503 the query is still "pending" with the failure in failureReason.
  // Only while a request is in flight: once retries are exhausted the 503 is final, and showing
  // "warming up" forever would hide that the service is down (QueryState shows "unavailable").
  const warming =
    fetching && (slow || isWarmingError(query.error) || isWarmingError(query.failureReason))
  return { ...query, warming }
}
