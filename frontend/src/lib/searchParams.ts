import type { Office, RequestKind, RequestStatus } from '../api/types'

export const PAGE_SIZE = 25

export const OFFICES = ['US', 'India'] satisfies Office[]
export const REQUEST_KINDS = ['session', 'review'] satisfies RequestKind[]
export const REQUEST_STATUSES = [
  'open',
  'accepted',
  'completed',
  'declined',
] satisfies RequestStatus[]

// URL values are untrusted text: narrow them to the API's types by lookup, never by cast.
export function parseOffice(value: string | null): Office | undefined {
  return OFFICES.find((o) => o === value)
}

export function parseKind(value: string | null): RequestKind | undefined {
  return REQUEST_KINDS.find((k) => k === value)
}

export function parseStatus(value: string | null): RequestStatus | undefined {
  return REQUEST_STATUSES.find((s) => s === value)
}

// 'true' = available, 'false' = fully booked, anything else = no filter.
export function parseAvailable(value: string | null): 'true' | 'false' | undefined {
  return value === 'true' || value === 'false' ? value : undefined
}

export function parseProficiency(value: string | null): number | undefined {
  const n = Number(value)
  return value !== null && Number.isInteger(n) && n >= 1 && n <= 5 ? n : undefined
}

export function parseOffset(value: string | null): number {
  const n = Number(value)
  return value !== null && Number.isInteger(n) && n > 0 ? n : 0
}

// Returns a copy of the params with one key set (or removed when empty). Any change other than
// paging itself sends the user back to the first page.
export function withParam(params: URLSearchParams, key: string, value: string): URLSearchParams {
  const next = new URLSearchParams(params)
  if (value === '' || (key === 'offset' && value === '0')) next.delete(key)
  else next.set(key, value)
  if (key !== 'offset') next.delete('offset')
  return next
}
