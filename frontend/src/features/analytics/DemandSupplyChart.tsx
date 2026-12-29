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
import { demandSummary } from './analyticsData'
import { ChartBody } from './ChartBody'
import { ChartSection } from './ChartSection'
import { CHART_HEIGHT, DEMAND_COLOR, EMPTY_TEXT, INITIAL_SIZE, SUPPLY_COLOR } from './chartStyle'

export function DemandSupplyChart() {
  const query = useApiQuery(['analytics', 'demand-supply'], () =>
    api.GET('/api/analytics/demand-supply'),
  )
  return (
    <ChartSection title="Demand vs supply by skill">
      <QueryState
        query={query}
        what="demand and supply"
        emptyText={EMPTY_TEXT}
        isEmpty={(d) => d.items.length === 0}
      >
        {(data) => (
          <ChartBody
            caption="Demand is every request for a skill; supply is consultants with proficiency 3 or higher."
            summary={demandSummary(data.items)}
            table={{
              head: ['Skill', 'Requests', 'Supply'],
              rows: data.items.map((i) => [i.skill, i.request_count, i.supply_count]),
            }}
          >
            <ResponsiveContainer width="100%" height={CHART_HEIGHT} initialDimension={INITIAL_SIZE}>
              <BarChart data={data.items}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="skill" interval={0} angle={-30} textAnchor="end" height={70} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Legend verticalAlign="top" />
                <Bar dataKey="request_count" name="Requests" fill={DEMAND_COLOR} />
                <Bar dataKey="supply_count" name="Supply" fill={SUPPLY_COLOR} />
              </BarChart>
            </ResponsiveContainer>
          </ChartBody>
        )}
      </QueryState>
    </ChartSection>
  )
}
