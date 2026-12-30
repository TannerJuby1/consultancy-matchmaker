import { Link, useParams } from 'react-router'
import { api } from '../../api/client'
import { ComingSoonButton } from '../../components/ComingSoonButton'
import { QueryState } from '../../components/QueryState'
import { RequestsTable } from '../../components/RequestsTable'
import { Section } from '../../components/Section'
import { formatDate } from '../../lib/format'
import { useApiQuery } from '../../lib/useApiQuery'

function ConsultantProfile({ id }: { id: number }) {
  const query = useApiQuery(['consultant', id], () =>
    api.GET('/api/consultants/{consultant_id}', { params: { path: { consultant_id: id } } }),
  )
  return (
    <QueryState query={query} what="profile">
      {(c) => (
        <>
          <h2>{c.name}</h2>
          <p className="meta">
            {c.email} · {c.office} ({c.timezone}, {c.work_start_hour}:00-{c.work_end_hour}:00) ·{' '}
            {c.available ? 'available' : 'fully booked'}
          </p>
          <ComingSoonButton
            label="Request a session"
            itemId="request-expert-session"
            context={`with ${c.name}`}
          />

          <Section title="Skills">
            {c.skills.length === 0 ? (
              <p className="empty">No skills recorded.</p>
            ) : (
              <ul>
                {c.skills.map((s) => (
                  <li key={s.skill_id}>
                    <strong>{s.name}</strong> proficiency {s.proficiency}/5, {s.years_experience}{' '}
                    yrs
                  </li>
                ))}
              </ul>
            )}
          </Section>

          <Section title="Assignments">
            {c.assignments.length === 0 ? (
              <p className="empty">No assignments.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th scope="col">Project</th>
                    <th scope="col">Client</th>
                    <th scope="col">Role</th>
                    <th scope="col">Dates</th>
                    <th scope="col">Allocation</th>
                  </tr>
                </thead>
                <tbody>
                  {c.assignments.map((a) => (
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
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Section>

          <Section title="Requests made">
            {c.requests_made.length === 0 ? (
              <p className="empty">No requests made.</p>
            ) : (
              <RequestsTable requests={c.requests_made} />
            )}
          </Section>

          <Section title="Requests received">
            {c.requests_received.length === 0 ? (
              <p className="empty">No requests received.</p>
            ) : (
              <RequestsTable requests={c.requests_received} />
            )}
          </Section>
        </>
      )}
    </QueryState>
  )
}

export function ConsultantPage() {
  const id = Number(useParams().id)
  if (!Number.isInteger(id) || id < 1) {
    return (
      <p className="notice error" role="alert">
        Something went wrong: that is not a valid consultant id.
      </p>
    )
  }
  return <ConsultantProfile id={id} />
}
