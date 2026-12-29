import type { ReactNode } from 'react'
import { errorMessage, isWarmingError, type ApiQuery } from '../lib/useApiQuery'

type Props<T> = {
  query: ApiQuery<T>
  /** Plural noun for the loading text, e.g. "consultants". */
  what: string
  emptyText?: string
  // Called only once data exists, so callers get a defined value (no `| undefined`).
  isEmpty?: (data: NonNullable<T>) => boolean
  children: (data: NonNullable<T>) => ReactNode
}

export const WARMING_TEXT =
  'The database is warming up (it sleeps when idle). This can take a few seconds, hang on.'

export const UNAVAILABLE_TEXT = 'The service is unavailable right now.'

function Notice({ query, stale }: { query: ApiQuery<unknown>; stale?: boolean }) {
  const retry = (
    <button type="button" onClick={() => void query.refetch()}>
      Try again
    </button>
  )
  // A 503 that reaches here has already been retried automatically (and `warming` told the user
  // so meanwhile): it is the final answer, so say the service is down instead of "warming up".
  if (isWarmingError(query.error)) {
    return (
      <div className="notice error" role="alert">
        <p>
          {UNAVAILABLE_TEXT}
          {stale ? ' The results below may be out of date.' : ''}
        </p>
        {retry}
      </div>
    )
  }
  return (
    <div className="notice error" role="alert">
      <p>
        Something went wrong: {errorMessage(query.error)}
        {stale ? ' The results below may be out of date.' : ''}
      </p>
      {retry}
    </div>
  )
}

// For small widgets (header, dropdown) that keep showing cached data: a short inline notice when
// the latest refresh failed, so stale content is never presented as current.
export function RefreshFailed({ query }: { query: ApiQuery<unknown> }) {
  if (!query.data || !query.isError || query.isFetching) return null
  return (
    <span className="meta" role="status">
      Could not refresh, showing saved data.
    </span>
  )
}

// Every data screen goes through here so loading, empty, error and warming-up look the same.
export function QueryState<T>({ query, what, emptyText, isEmpty, children }: Props<T>) {
  const failed = query.isError && !query.isFetching
  const data = query.data
  if (data !== undefined && data !== null) {
    return (
      <>
        {failed && <Notice query={query} stale />}
        {isEmpty?.(data) ? <p className="empty">{emptyText}</p> : children(data)}
      </>
    )
  }
  if (failed) return <Notice query={query} />
  if (query.fetchStatus === 'paused') {
    return (
      <p className="notice" role="status">
        You appear to be offline. We will load {what} when the connection is back.
      </p>
    )
  }
  if (query.warming) {
    return (
      <p className="notice warming" role="status">
        {WARMING_TEXT}
      </p>
    )
  }
  return (
    <p className="notice" role="status">
      Loading {what}…
    </p>
  )
}
