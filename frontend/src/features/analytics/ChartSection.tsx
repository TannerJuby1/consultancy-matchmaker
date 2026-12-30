import { useId, type ReactNode } from 'react'

// A titled chart region: the heading always shows, whatever the state of the data inside.
export function ChartSection({ title, children }: { title: string; children: ReactNode }) {
  const id = useId()
  return (
    <section className="chart" aria-labelledby={id}>
      <h3 id={id}>{title}</h3>
      {children}
    </section>
  )
}
