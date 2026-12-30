import type { AllocationMonth } from '../../api/types'

// The 100% line: one consultant working full time.
export const FULL_TIME_PCT = 100

// One sentence read out for the chart (role="img"); the table below has the exact numbers.
export function allocationSummary(timeline: AllocationMonth[]): string {
  const first = timeline[0]
  const last = timeline[timeline.length - 1]
  const peak = timeline.reduce((best, m) => (m.allocation_pct > best.allocation_pct ? m : best))
  const over = timeline.filter((m) => m.allocation_pct > FULL_TIME_PCT).length
  const months = `${timeline.length} month${timeline.length === 1 ? '' : 's'}`
  return (
    `Bar chart of allocation by month over ${months}, ${first.month} to ${last.month}: ` +
    `peak ${peak.allocation_pct}% in ${peak.month}.` +
    (over > 0 ? ` Over 100% in ${over} month${over === 1 ? '' : 's'}.` : '')
  )
}
