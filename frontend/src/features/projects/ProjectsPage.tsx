import { Link, useSearchParams } from 'react-router'
import { api } from '../../api/client'
import { EmptyPage } from '../../components/EmptyPage'
import { Pagination } from '../../components/Pagination'
import { QueryState } from '../../components/QueryState'
import { PAGE_SIZE, parseOffset, withParam } from '../../lib/searchParams'
import { useApiQuery } from '../../lib/useApiQuery'

export function ProjectsPage() {
  const [params, setParams] = useSearchParams()
  const offset = parseOffset(params.get('offset'))
  const query = useApiQuery(['projects', { offset }], () =>
    api.GET('/api/projects', { params: { query: { limit: PAGE_SIZE, offset } } }),
  )
  return (
    <>
      <h2>Projects</h2>
      <QueryState
        query={query}
        what="projects"
        emptyText="No projects yet."
        isEmpty={(page) => page.items.length === 0 && page.total === 0 && page.offset === 0}
      >
        {(page) =>
          page.items.length === 0 ? (
            <EmptyPage
              total={page.total}
              limit={page.limit}
              offset={page.offset}
              onOffsetChange={(n) => setParams(withParam(params, 'offset', String(n)))}
            />
          ) : (
            <>
              <table>
                <thead>
                  <tr>
                    <th scope="col">Project</th>
                    <th scope="col">Client</th>
                    <th scope="col">Team size</th>
                  </tr>
                </thead>
                <tbody>
                  {page.items.map((p) => (
                    <tr key={p.id}>
                      <td>
                        <Link to={`/projects/${p.id}`}>{p.name}</Link>
                      </td>
                      <td>{p.client.name}</td>
                      <td>{p.team_size}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <Pagination
                total={page.total}
                limit={page.limit}
                offset={page.offset}
                onOffsetChange={(n) => setParams(withParam(params, 'offset', String(n)))}
              />
            </>
          )
        }
      </QueryState>
    </>
  )
}
