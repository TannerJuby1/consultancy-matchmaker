import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../../api/client'
import { QueryState } from '../../components/QueryState'
import { useApiQuery } from '../../lib/useApiQuery'
import { coverageRows, coverageSummary, OFFICES } from './analyticsData'
import { ChartBody } from './ChartBody'
import { ChartSection } from './ChartSection'
import { CHART_HEIGHT, EMPTY_TEXT, INITIAL_SIZE, OFFICE_COLORS } from './chartStyle'

export function SkillCoverageChart() {
  const query = useApiQuery(['analytics', 'skill-coverage'], () =>
    api.GET('/api/analytics/skill-coverage'),
  )
  return (
    <ChartSection title="Skill coverage by office">
      <QueryState
        query={query}
        what="skill coverage"
        emptyText={EMPTY_TEXT}
        isEmpty={(d) => d.items.length === 0}
      >
        {(data) => {
          const rows = coverageRows(data.items)
          return (
            <ChartBody
              caption="Consultants who list each skill, by office. Location means office (US or India)."
              summary={coverageSummary(data.items)}
              table={{
                head: ['Skill', ...OFFICES],
                rows: rows.map((r) => [r.skill, ...OFFICES.map((o) => r[o])]),
              }}
            >
              <ResponsiveContainer
                width="100%"
                height={CHART_HEIGHT}
                initialDimension={INITIAL_SIZE}
              >
                <BarChart data={rows}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="skill" interval={0} angle={-30} textAnchor="end" height={70} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Legend verticalAlign="top" />
                  {OFFICES.map((office) => (
                    <Bar key={office} dataKey={office} name={office} fill={OFFICE_COLORS[office]} />
                  ))}
                </BarChart>
              </ResponsiveContainer>
            </ChartBody>
          )
        }}
      </QueryState>
    </ChartSection>
  )
}
