import { useSearchParams } from 'react-router'
import { api } from '../../api/client'
import { EmptyPage } from '../../components/EmptyPage'
import { Pagination } from '../../components/Pagination'
import { QueryState } from '../../components/QueryState'
import { RequestsTable } from '../../components/RequestsTable'
import { plural } from '../../lib/format'
import {
  PAGE_SIZE,
  REQUEST_KINDS,
  REQUEST_STATUSES,
  parseKind,
  parseOffset,
  parseStatus,
  withParam,
} from '../../lib/searchParams'
import { useApiQuery } from '../../lib/useApiQuery'

function capitalize(word: string) {
  return word.charAt(0).toUpperCase() + word.slice(1)
}

export function RequestsPage() {
  const [params, setParams] = useSearchParams()
  const status = parseStatus(params.get('status'))
  const kind = parseKind(params.get('kind'))
  const offset = parseOffset(params.get('offset'))

  const query = useApiQuery(['requests', { status, kind, offset }], () =>
    api.GET('/api/requests', { params: { query: { status, kind, limit: PAGE_SIZE, offset } } }),
  )

  return (
    <>
      <h2>Requests</h2>
      <div className="filters">
        <label>
          Status
          <select
            value={status ?? ''}
            onChange={(e) => setParams(withParam(params, 'status', e.target.value))}
          >
            <option value="">Any status</option>
            {REQUEST_STATUSES.map((s) => (
              <option key={s} value={s}>
                {capitalize(s)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Kind
          <select
            value={kind ?? ''}
            onChange={(e) => setParams(withParam(params, 'kind', e.target.value))}
          >
            <option value="">Any kind</option>
            {REQUEST_KINDS.map((k) => (
              <option key={k} value={k}>
                {capitalize(k)}
              </option>
            ))}
          </select>
        </label>
      </div>
      <QueryState
        query={query}
        what="requests"
        emptyText="No requests match these filters."
        isEmpty={(page) => page.items.length === 0 && page.total === 0 && page.offset === 0}
      >
        {(page) =>
          page.items.length === 0 ? (
            <EmptyPage
              total={page.total}
              limit={page.limit}
              offset={page.offset}
              onOffsetChange={(n) => setParams(withParam(params, 'offset', String(n)))}
            />
          ) : (
            <>
              <p>{plural(page.total, 'request')}</p>
              <RequestsTable requests={page.items} />
              <Pagination
                total={page.total}
                limit={page.limit}
                offset={page.offset}
                onOffsetChange={(n) => setParams(withParam(params, 'offset', String(n)))}
              />
            </>
          )
        }
      </QueryState>
    </>
  )
}
