import { api } from '../api/client'
import { useApiQuery } from '../lib/useApiQuery'
import { QueryState } from './QueryState'

// The app is read-only. Planned write features come from /api/roadmap and are shown as disabled
// buttons so the intent is visible without any write path existing.
export function RoadmapPanel() {
  const query = useApiQuery(['roadmap'], () => api.GET('/api/roadmap'))
  return (
    <aside className="roadmap" aria-label="Roadmap">
      <h2>Roadmap: coming soon</h2>
      <QueryState
        query={query}
        what="roadmap"
        emptyText="Nothing planned yet."
        isEmpty={(r) => r.items.length === 0}
      >
        {(roadmap) => (
          <ul>
            {roadmap.items.map((item) => (
              <li key={item.id}>
                <button type="button" disabled title="Coming soon">
                  {item.title}
                </button>
                <span className="badge">Coming soon</span>
                <p>{item.description}</p>
              </li>
            ))}
          </ul>
        )}
      </QueryState>
    </aside>
  )
}
