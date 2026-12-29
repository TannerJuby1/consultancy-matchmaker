type Props = {
  total: number
  limit: number
  offset: number
  onOffsetChange: (offset: number) => void
}

export function Pagination({ total, limit, offset, onOffsetChange }: Props) {
  if (total <= limit && offset === 0) return null
  const outOfRange = offset >= total
  const first = offset + 1
  const last = Math.min(offset + limit, total)
  return (
    <nav className="pagination" aria-label="Pages">
      <button
        type="button"
        disabled={offset <= 0}
        onClick={() => onOffsetChange(Math.max(0, offset - limit))}
      >
        Previous
      </button>
      <span>{outOfRange ? `0 of ${total}` : `${first}-${last} of ${total}`}</span>
      <button
        type="button"
        disabled={offset + limit >= total}
        onClick={() => onOffsetChange(offset + limit)}
      >
        Next
      </button>
    </nav>
  )
}
