import { Link } from 'react-router'
import { api } from '../../api/client'
import type { Assignment, MatchRequest, MeProfile } from '../../api/types'
import { ComingSoonButton } from '../../components/ComingSoonButton'
import { QueryState } from '../../components/QueryState'
import { RequestsTable } from '../../components/RequestsTable'
import { Section } from '../../components/Section'
import { formatDate } from '../../lib/format'
import { ApiError, useApiQuery } from '../../lib/useApiQuery'
import { ChartSection } from '../analytics/ChartSection'
import { AllocationChart } from './AllocationChart'

// Exact text of the API's "no consultant has your email" 404; any other 404 is a real error.
export const NO_PROFILE_DETAIL = 'No consultant profile for you yet'

function NoProfile() {
  return (
    <>
      <h2>You don't have a consultant profile yet</h2>
      <p>
        Your sign-in email is not on the consultant roster, so there is no personal home to show.
        You can still look around: <Link to="/discover">Discover</Link> consultants,{' '}
        <Link to="/projects">Projects</Link> and the <Link to="/analytics">Analytics</Link>.
      </p>
    </>
  )
}

function Stats({ profile, activeProjects }: { profile: MeProfile; activeProjects: number }) {
  const { consultant, allocation } = profile
  return (
    <ul className="stats" aria-label="At a glance">
      <li>
        <span className="stat-label">Skills</span>
        <strong>{consultant.skills.length}</strong>
      </li>
      <li>
        <span className="stat-label">Active projects</span>
        <strong>{activeProjects}</strong>
      </li>
      <li>
        <span className="stat-label">Requests I sent that are pending</span>
        <strong>{profile.sent_pending}</strong>
      </li>
      <li>
        <span className="stat-label">Requests waiting for me</span>
        <strong>{profile.received_pending}</strong>
      </li>
      <li>
        <span className="stat-label">Current allocation</span>
        <strong>{allocation.current_allocation_pct}%</strong>
        <span className="stat-note">{allocation.capacity_pct}% capacity</span>
      </li>
    </ul>
  )
}

type ProjectStatus = 'Upcoming' | 'Active' | 'Past'

// Dates are inclusive and ISO strings compare correctly as text. `asOf` is the API's "today"
// (the same day its allocation numbers use), never the browser's clock.
function statusOf(a: Assignment, asOf: string): ProjectStatus {
  if (a.start_date > asOf) return 'Upcoming'
  return a.end_date >= asOf ? 'Active' : 'Past'
}

function MyProjects({ assignments, asOf }: { assignments: Assignment[]; asOf: string }) {
  if (assignments.length === 0) return <p className="empty">No projects yet.</p>
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Project</th>
          <th scope="col">Client</th>
          <th scope="col">Role</th>
          <th scope="col">Dates</th>
          <th scope="col">Allocation</th>
          <th scope="col">Status</th>
        </tr>
      </thead>
      <tbody>
        {assignments.map((a) => (
          <tr key={a.id}>
            <td>
              <Link to={`/projects/${a.project.id}`}>{a.project.name}</Link>
            </td>
            <td>{a.client.name}</td>
            <td>{a.role}</td>
            <td>
              {formatDate(a.start_date)} to {formatDate(a.end_date)}
            </td>
            <td>{a.allocation_pct}%</td>
            <td>{statusOf(a, asOf)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function WaitingRequests({ requests }: { requests: MatchRequest[] }) {
  if (requests.length === 0) return <p className="empty">No requests are waiting for you.</p>
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Skill</th>
          <th scope="col">Kind</th>
          <th scope="col">Requester</th>
          <th scope="col">Created</th>
          <th scope="col">Respond</th>
        </tr>
      </thead>
      <tbody>
        {requests.map((r) => {
          const context = `${r.skill.name} request from ${r.requester.name}`
          return (
            <tr key={r.id}>
              <td>{r.skill.name}</td>
              <td>{r.kind}</td>
              <td>
                <Link to={`/consultants/${r.requester.id}`}>{r.requester.name}</Link>
              </td>
              <td>{formatDate(r.created_at)}</td>
              <td className="actions">
                <ComingSoonButton label="Accept" itemId="respond-to-request" context={context} />{' '}
                <ComingSoonButton label="Decline" itemId="respond-to-request" context={context} />
              </td>
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}

function Home({ profile }: { profile: MeProfile }) {
  const { consultant } = profile
  const asOf = profile.allocation.as_of
  // Distinct projects: two overlapping assignments on one project are still one project.
  const activeProjects = new Set(
    consultant.assignments.filter((a) => statusOf(a, asOf) === 'Active').map((a) => a.project.id),
  ).size
  const waiting = consultant.requests_received.filter((r) => r.status === 'open')
  return (
    <>
      <h2>Hello, {consultant.name}</h2>
      <Stats profile={profile} activeProjects={activeProjects} />

      <Section title="My skills">
        {consultant.skills.length === 0 ? (
          <p className="empty">No skills recorded.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th scope="col">Skill</th>
                <th scope="col">Proficiency</th>
                <th scope="col">Years</th>
              </tr>
            </thead>
            <tbody>
              {consultant.skills.map((s) => (
                <tr key={s.skill_id}>
                  <td>{s.name}</td>
                  <td>{s.proficiency}</td>
                  <td>{s.years_experience}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <div>
          <ComingSoonButton label="Update my skills" itemId="update-skills" />
        </div>
      </Section>

      <Section title="My projects">
        <MyProjects assignments={consultant.assignments} asOf={asOf} />
      </Section>

      <Section title="Requests I sent">
        {consultant.requests_made.length === 0 ? (
          <p className="empty">You have not sent any requests.</p>
        ) : (
          <RequestsTable requests={consultant.requests_made} />
        )}
      </Section>

      <Section title="Requests waiting for me">
        <WaitingRequests requests={waiting} />
      </Section>

      <ChartSection title="Allocation over time">
        <AllocationChart timeline={profile.allocation.timeline} />
      </ChartSection>
    </>
  )
}

export function HomePage() {
  const query = useApiQuery(['my-profile'], () => api.GET('/api/me/profile'))
  // "No profile" is a normal outcome for someone who is not on the roster, not a failure.
  if (
    query.isError &&
    !query.isFetching &&
    query.error instanceof ApiError &&
    query.error.status === 404 &&
    query.error.message === NO_PROFILE_DETAIL
  ) {
    return <NoProfile />
  }
  return (
    <QueryState query={query} what="your profile">
      {(profile) => <Home profile={profile} />}
    </QueryState>
  )
}
