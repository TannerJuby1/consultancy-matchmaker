import { Pagination } from './Pagination'

type Props = {
  total: number
  limit: number
  offset: number
  onOffsetChange: (offset: number) => void
}

// Shown when a page has no rows although the list is not empty (e.g. a stale ?offset=100 link).
export function EmptyPage(props: Props) {
  return (
    <>
      <p className="empty">No results on this page.</p>
      <button type="button" onClick={() => props.onOffsetChange(0)}>
        Back to first page
      </button>
      <Pagination {...props} />
    </>
  )
}
