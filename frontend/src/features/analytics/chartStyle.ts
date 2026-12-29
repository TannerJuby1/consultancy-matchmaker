import type { Office, RequestStatus } from '../../api/types'

export const CHART_HEIGHT = 320
// Size used until the browser has measured the container (and in jsdom, which never measures).
export const INITIAL_SIZE = { width: 800, height: CHART_HEIGHT }
export const EMPTY_TEXT = 'No analytics data yet. Run the pipeline to fill the gold tables.'

export const OFFICE_COLORS: Record<Office, string> = { US: '#2563eb', India: '#f59e0b' }
export const STATUS_COLORS: Record<RequestStatus, string> = {
  open: '#2563eb',
  accepted: '#16a34a',
  completed: '#6b7280',
  declined: '#dc2626',
}
export const DEMAND_COLOR = '#dc2626'
export const SUPPLY_COLOR = '#16a34a'
