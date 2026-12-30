import {
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { AllocationMonth } from '../../api/types'
import { ChartBody } from '../analytics/ChartBody'
import { CHART_HEIGHT, INITIAL_SIZE, SUPPLY_COLOR } from '../analytics/chartStyle'
import { allocationSummary, FULL_TIME_PCT } from './allocationData'

export function AllocationChart({ timeline }: { timeline: AllocationMonth[] }) {
  if (timeline.length === 0) return <p className="empty">No allocation to chart yet.</p>
  return (
    <ChartBody
      caption="Total allocation of all your assignments that overlap each month. 100% is full time; above it you are over-booked."
      summary={allocationSummary(timeline)}
      table={{
        head: ['Month', 'Allocation (%)'],
        rows: timeline.map((m) => [m.month, m.allocation_pct]),
      }}
    >
      <ResponsiveContainer width="100%" height={CHART_HEIGHT} initialDimension={INITIAL_SIZE}>
        <BarChart data={timeline}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="month" />
          {/* Always reaches 100 so the reference line shows, and grows if someone is over-booked. */}
          <YAxis
            allowDecimals={false}
            unit="%"
            domain={[0, (max: number) => Math.max(FULL_TIME_PCT, max)]}
          />
          <Tooltip />
          <ReferenceLine
            y={FULL_TIME_PCT}
            stroke="#dc2626"
            strokeDasharray="4 4"
            label="Full time (100%)"
          />
          <Bar dataKey="allocation_pct" name="Allocation" fill={SUPPLY_COLOR} />
        </BarChart>
      </ResponsiveContainer>
    </ChartBody>
  )
}
