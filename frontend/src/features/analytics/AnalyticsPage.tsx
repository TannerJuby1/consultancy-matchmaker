import { CollabFlowChart } from './CollabFlowChart'
import { DemandSupplyChart } from './DemandSupplyChart'
import { SkillCoverageChart } from './SkillCoverageChart'

export function AnalyticsPage() {
  return (
    <>
      <h2>Analytics</h2>
      <SkillCoverageChart />
      <DemandSupplyChart />
      <CollabFlowChart />
    </>
  )
}
