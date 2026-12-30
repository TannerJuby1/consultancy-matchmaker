import { Route, Routes } from 'react-router'
import { Layout } from './components/Layout'
import { AnalyticsPage } from './features/analytics/AnalyticsPage'
import { ConsultantPage } from './features/consultant/ConsultantPage'
import { DiscoverPage } from './features/discover/DiscoverPage'
import { HomePage } from './features/home/HomePage'
import { ProjectDetailPage } from './features/projects/ProjectDetailPage'
import { ProjectsPage } from './features/projects/ProjectsPage'
import { RequestsPage } from './features/requests/RequestsPage'

// Routes only; the router and the query client are provided in main.tsx (and by tests).
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="discover" element={<DiscoverPage />} />
        <Route path="consultants/:id" element={<ConsultantPage />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="projects/:id" element={<ProjectDetailPage />} />
        <Route path="requests" element={<RequestsPage />} />
        <Route path="analytics" element={<AnalyticsPage />} />
        <Route path="*" element={<p className="notice error">Page not found.</p>} />
      </Route>
    </Routes>
  )
}
