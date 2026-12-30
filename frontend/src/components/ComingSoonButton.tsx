import { useId, useLayoutEffect, useRef, useState } from 'react'
import { api } from '../api/client'
import { useApiQuery } from '../lib/useApiQuery'

type Props = {
  /** Visible text of the action, e.g. "Accept". */
  label: string
  /** Id of the planned feature in /api/roadmap; its title and description fill the dialog. */
  itemId: string
  /** Extra words for assistive tech so repeated buttons differ, e.g. "with Ada Lovelace". */
  context?: string
}

// Shown if /api/roadmap is down or does not list the id: the dialog must still be honest.
const FALLBACK = 'This feature is coming soon.'

// An enabled button for an action that does not exist yet. It never writes anything: it only
// opens a native <dialog> that says it is coming soon and that the app is read-only today.
export function ComingSoonButton({ label, itemId, context }: Props) {
  // Same key everywhere, so the roadmap is fetched once and shared by every button.
  const roadmap = useApiQuery(['roadmap'], () => api.GET('/api/roadmap'))
  const item = roadmap.data?.items.find((i) => i.id === itemId)
  const dialogRef = useRef<HTMLDialogElement>(null)
  const triggerRef = useRef<HTMLButtonElement>(null)
  const [open, setOpen] = useState(false)
  const titleId = useId()

  // Two steps on purpose: the click only asks to open, which renders the heading and Close
  // button; this effect then calls showModal() so the browser's initial focus finds them.
  useLayoutEffect(() => {
    const dialog = dialogRef.current
    if (open && dialog && !dialog.open) dialog.showModal()
  }, [open])

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        aria-label={context ? `${label} ${context}` : undefined}
        onClick={() => setOpen(true)}
      >
        {label}
      </button>
      {/* Esc and the Close button both end in the dialog's `close` event. */}
      <dialog
        ref={dialogRef}
        aria-labelledby={titleId}
        onClose={() => {
          setOpen(false)
          triggerRef.current?.focus()
        }}
      >
        {open && (
          <>
            <h2 id={titleId}>{item?.title ?? label}</h2>
            {item && <p>{item.description}</p>}
            <p>
              <strong>{item ? 'Coming soon.' : FALLBACK}</strong> This app is read-only today, so
              nothing was changed.
            </p>
            <button type="button" onClick={() => dialogRef.current?.close()}>
              Close
            </button>
          </>
        )}
      </dialog>
    </>
  )
}
