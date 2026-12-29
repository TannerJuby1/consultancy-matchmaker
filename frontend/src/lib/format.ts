// API timestamps are ISO strings; the date part is all the screens need.
export function formatDate(iso: string): string {
  return iso.slice(0, 10)
}

export function plural(count: number, singular: string, pluralForm = `${singular}s`): string {
  return `${count} ${count === 1 ? singular : pluralForm}`
}
