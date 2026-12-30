import type {
  CollabFlow,
  DemandSupply,
  Office,
  RequestStatus,
  SkillCoverage,
} from '../../api/types'

// UI view models: the API's long format reshaped for the charts and their data tables, plus the
// one-sentence summaries read out by screen readers.

export const OFFICES: Office[] = ['US', 'India']
export const STATUSES: RequestStatus[] = ['open', 'accepted', 'completed', 'declined']

export type CoverageRow = { skill: string } & Record<Office, number>
export type FlowRow = { flow: string } & Record<RequestStatus, number>

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`

export function coverageRows(items: SkillCoverage[]): CoverageRow[] {
  const bySkill = new Map<string, CoverageRow>()
  for (const item of items) {
    const row = bySkill.get(item.skill) ?? { skill: item.skill, US: 0, India: 0 }
    row[item.office] += item.consultant_count
    bySkill.set(item.skill, row)
  }
  return [...bySkill.values()].sort((a, b) => a.skill.localeCompare(b.skill))
}

export function coverageSummary(items: SkillCoverage[]): string {
  const rows = coverageRows(items)
  const total = (r: CoverageRow) => r.US + r.India
  const top = rows.reduce((best, r) => (total(r) > total(best) ? r : best))
  return (
    `Grouped bar chart of consultants per skill, by office (${OFFICES.join(', ')}): ` +
    `${plural(items.length, 'skill-office group')} across ${plural(rows.length, 'skill')}. ` +
    `${top.skill} has the most consultants (${total(top)}).`
  )
}

export function demandSummary(items: DemandSupply[]): string {
  const short = items
    .filter((i) => i.request_count > i.supply_count)
    .reduce<DemandSupply | undefined>((worst, i) => {
      const gap = i.request_count - i.supply_count
      return worst === undefined || gap > worst.request_count - worst.supply_count ? i : worst
    }, undefined)
  const verdict = short
    ? `Biggest shortfall: ${short.skill}, ${short.request_count} requests for ${plural(short.supply_count, 'consultant')}.`
    : 'No skill has more requests than supply.'
  return `Bar chart of requests against supply for ${plural(items.length, 'skill')}. ${verdict}`
}

export function flowRows(items: CollabFlow[]): FlowRow[] {
  const byFlow = new Map<string, FlowRow>()
  for (const item of items) {
    const flow = `${item.requester_office} to ${item.expert_office}`
    const row = byFlow.get(flow) ?? { flow, open: 0, accepted: 0, completed: 0, declined: 0 }
    row[item.status] += item.request_count
    byFlow.set(flow, row)
  }
  return [...byFlow.values()].sort((a, b) => a.flow.localeCompare(b.flow))
}

export function flowSummary(items: CollabFlow[]): string {
  const rows = flowRows(items)
  const total = (r: FlowRow) => STATUSES.reduce((sum, s) => sum + r[s], 0)
  const all = rows.reduce((sum, r) => sum + total(r), 0)
  const top = rows.reduce((best, r) => (total(r) > total(best) ? r : best))
  return (
    `Stacked bar chart of ${plural(all, 'request')} across ${plural(rows.length, 'office pair')}, ` +
    `by status. ${top.flow} has the most (${total(top)}).`
  )
}
