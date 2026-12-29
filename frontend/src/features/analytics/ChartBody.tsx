import type { ReactNode } from 'react'

type Props = {
  /** Plain-English definition of the metric, shown right below the chart. */
  caption: string
  /** One sentence read out for the chart (role="img"). */
  summary: string
  /** The same numbers as a table, for keyboard and screen-reader users. */
  table: { head: string[]; rows: (string | number)[][] }
  children: ReactNode
}

// The chart as one labelled image, its caption, and a collapsible table with the exact values.
export function ChartBody({ caption, summary, table, children }: Props) {
  return (
    <>
      <div role="img" aria-label={summary}>
        {children}
      </div>
      <p className="meta">{caption}</p>
      {/* Accessibility fallback (exact values for keyboard and screen-reader users) and the way
          to cross-check a bar against the SQL editor result for the same gold table. */}
      <details>
        <summary>Show data as a table</summary>
        <table>
          <thead>
            <tr>
              {table.head.map((h) => (
                <th key={h} scope="col">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {table.rows.map((row) => (
              <tr key={String(row[0])}>
                {row.map((cell, i) =>
                  i === 0 ? (
                    <th key={i} scope="row">
                      {cell}
                    </th>
                  ) : (
                    <td key={i}>{cell}</td>
                  ),
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </>
  )
}
