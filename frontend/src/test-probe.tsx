import { useLocation, useNavigate } from 'react-router'

// Test-only probe: shows the current URL and offers a browser-style Back button.
export function Probe() {
  const location = useLocation()
  const navigate = useNavigate()
  return (
    <div>
      <output aria-label="current url">{location.pathname + location.search}</output>
      <button onClick={() => navigate(-1)}>history back</button>
    </div>
  )
}
