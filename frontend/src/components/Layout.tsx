import { NavLink, Outlet } from 'react-router'
import { api } from '../api/client'
import { useApiQuery } from '../lib/useApiQuery'
import { RefreshFailed } from './QueryState'
import { RoadmapPanel } from './RoadmapPanel'

function CurrentUser() {
  const query = useApiQuery(['me'], () => api.GET('/api/me'))
  if (query.data) {
    return (
      <p className="current-user">
        Signed in as {query.data.name}
        {query.data.is_dev ? ' (dev user)' : ''} <RefreshFailed query={query} />
      </p>
    )
  }
  if (query.warming) return <p className="current-user">Waking up the database…</p>
  return <p className="current-user">{query.isError ? 'User unavailable' : 'Loading user…'}</p>
}

export function Layout() {
  return (
    <div className="app">
      <header>
        <h1>Skill &amp; Knowledge Matchmaker</h1>
        <nav aria-label="Main">
          <NavLink to="/" end>
            Discover
          </NavLink>
          <NavLink to="/projects">Projects</NavLink>
          <NavLink to="/requests">Requests</NavLink>
          <NavLink to="/analytics">Analytics</NavLink>
        </nav>
        <CurrentUser />
      </header>
      <div className="body">
        <main>
          <Outlet />
        </main>
        <RoadmapPanel />
      </div>
    </div>
  )
}
