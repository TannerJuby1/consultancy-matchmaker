import { useId, type ReactNode } from 'react'

// A titled region; the heading names it for screen readers (and for tests).
export function Section({ title, children }: { title: string; children: ReactNode }) {
  const id = useId()
  return (
    <section aria-labelledby={id}>
      <h2 id={id}>{title}</h2>
      {children}
    </section>
  )
}
