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
import { flowRows, flowSummary, STATUSES } from './analyticsData'
import { ChartBody } from './ChartBody'
import { ChartSection } from './ChartSection'
import { CHART_HEIGHT, EMPTY_TEXT, INITIAL_SIZE, STATUS_COLORS } from './chartStyle'

export function CollabFlowChart() {
  const query = useApiQuery(['analytics', 'collab-flow'], () =>
    api.GET('/api/analytics/collab-flow'),
  )
  return (
    <ChartSection title="Collaboration flow between offices">
      <QueryState
        query={query}
        what="collaboration flow"
        emptyText={EMPTY_TEXT}
        isEmpty={(d) => d.items.length === 0}
      >
        {(data) => {
          const rows = flowRows(data.items)
          return (
            <ChartBody
              caption="Requests from the requester's office to the expert's office, split by status. Every request is counted."
              summary={flowSummary(data.items)}
              table={{
                head: ['Requester to expert', ...STATUSES],
                rows: rows.map((r) => [r.flow, ...STATUSES.map((s) => r[s])]),
              }}
            >
              <ResponsiveContainer
                width="100%"
                height={CHART_HEIGHT}
                initialDimension={INITIAL_SIZE}
              >
                <BarChart data={rows}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="flow" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Legend verticalAlign="top" />
                  {STATUSES.map((status) => (
                    <Bar
                      key={status}
                      dataKey={status}
                      name={status}
                      stackId="status"
                      fill={STATUS_COLORS[status]}
                    />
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
