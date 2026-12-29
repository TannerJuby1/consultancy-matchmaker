import { useEffect, useState } from 'react'
import { api } from './api/client'

export default function App() {
  const [status, setStatus] = useState('checking...')

  useEffect(() => {
    api
      .GET('/api/health')
      .then(({ data }) => setStatus(data ? data.status : 'unreachable'))
      .catch(() => setStatus('unreachable'))
  }, [])

  return (
    <main>
      <h1>Skill &amp; Knowledge Matchmaker</h1>
      <p>API status: {status}</p>
    </main>
  )
}
