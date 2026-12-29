import { Link } from 'react-router'
import type { MatchRequest } from '../api/types'
import { formatDate } from '../lib/format'

export function RequestsTable({ requests }: { requests: MatchRequest[] }) {
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Skill</th>
          <th scope="col">Kind</th>
          <th scope="col">Status</th>
          <th scope="col">Requester</th>
          <th scope="col">Expert</th>
          <th scope="col">Created</th>
        </tr>
      </thead>
      <tbody>
        {requests.map((r) => (
          <tr key={r.id}>
            <td>{r.skill.name}</td>
            <td>{r.kind}</td>
            <td>{r.status}</td>
            <td>
              <Link to={`/consultants/${r.requester.id}`}>{r.requester.name}</Link>
            </td>
            <td>
              <Link to={`/consultants/${r.expert.id}`}>{r.expert.name}</Link>
            </td>
            <td>{formatDate(r.created_at)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
