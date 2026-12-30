import { Link, useParams } from 'react-router'
import { api } from '../../api/client'
import { QueryState } from '../../components/QueryState'
import { Section } from '../../components/Section'
import { formatDate, plural } from '../../lib/format'
import { useApiQuery } from '../../lib/useApiQuery'

function ProjectDetail({ id }: { id: number }) {
  const query = useApiQuery(['project', id], () =>
    api.GET('/api/projects/{project_id}', { params: { path: { project_id: id } } }),
  )
  return (
    <QueryState query={query} what="project">
      {(p) => (
        <>
          <h2>{p.name}</h2>
          <p className="meta">
            Client: {p.client.name} · {plural(p.team_size, 'person', 'people')} on the team
          </p>
          <Section title="Team">
            {p.assignments.length === 0 ? (
              <p className="empty">No assignments.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th scope="col">Consultant</th>
                    <th scope="col">Role</th>
                    <th scope="col">Dates</th>
                    <th scope="col">Allocation</th>
                  </tr>
                </thead>
                <tbody>
                  {p.assignments.map((a) => (
                    <tr key={a.id}>
                      <td>
                        <Link to={`/consultants/${a.consultant.id}`}>{a.consultant.name}</Link>
                      </td>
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
        </>
      )}
    </QueryState>
  )
}

export function ProjectDetailPage() {
  const id = Number(useParams().id)
  if (!Number.isInteger(id) || id < 1) {
    return (
      <p className="notice error" role="alert">
        Something went wrong: that is not a valid project id.
      </p>
    )
  }
  return <ProjectDetail id={id} />
}
