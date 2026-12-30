import '@testing-library/jest-dom/vitest'

// jsdom has no modal <dialog> behaviour. This stands in for the browser's: showModal opens,
// close() closes and fires `close`, and Esc closes the open dialogs (the browser's default).
// Focus return is the component's own job, so it is exercised for real.
if (typeof HTMLDialogElement.prototype.showModal !== 'function') {
  HTMLDialogElement.prototype.showModal = function showModal() {
    // Record what existed at this moment (a browser's initial focus depends on it), then focus
    // the first focusable element like a browser does.
    const hasHeading = this.querySelector('h2') !== null
    const first = this.querySelector<HTMLElement>('button, a[href], input, select, textarea')
    this.setAttribute('data-content-at-open', hasHeading && first ? 'heading+close' : 'empty')
    this.setAttribute('open', '')
    first?.focus()
  }
  HTMLDialogElement.prototype.close = function close() {
    if (!this.hasAttribute('open')) return
    this.removeAttribute('open')
    this.dispatchEvent(new Event('close'))
  }
  document.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return
    document.querySelectorAll('dialog[open]').forEach((d) => {
      if (d instanceof HTMLDialogElement) d.close()
    })
  })
}
