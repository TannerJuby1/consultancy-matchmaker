import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api } from '../../api/client'
import type { SkillPage } from '../../api/types'
import { ComingSoonButton } from '../../components/ComingSoonButton'
import { EmptyPage } from '../../components/EmptyPage'
import { Pagination } from '../../components/Pagination'
import { QueryState, RefreshFailed } from '../../components/QueryState'
import { plural } from '../../lib/format'
import {
  OFFICES,
  PAGE_SIZE,
  parseAvailable,
  parseOffice,
  parseOffset,
  parseProficiency,
  withParam,
} from '../../lib/searchParams'
import { errorMessage, useApiQuery, type ApiQuery } from '../../lib/useApiQuery'

// Small status line beside the skill dropdown; never blocks the consultant results.
function SkillsStatus({ query }: { query: ApiQuery<SkillPage> }) {
  if (query.data) {
    if (query.data.items.length === 0) return <span className="meta">No skills</span>
    return <RefreshFailed query={query} />
  }
  if (query.isError && !query.isFetching) {
    // A 503 here already survived the automatic retries, so it is reported as an error too.
    return (
      <span className="meta" role="alert">
        Skills unavailable: {errorMessage(query.error)}
      </span>
    )
  }
  return <span className="meta">{query.warming ? 'Skills are waking up…' : 'Loading skills…'}</span>
}

function SearchBox({ initial, onSearch }: { initial: string; onSearch: (q: string) => void }) {
  const [text, setText] = useState(initial)
  return (
    <form
      role="search"
      onSubmit={(e) => {
        e.preventDefault()
        onSearch(text.trim())
      }}
    >
      <label>
        Search
        <input
          type="search"
          value={text}
          maxLength={100}
          placeholder="Name or skill"
          onChange={(e) => setText(e.target.value)}
        />
      </label>
      <button type="submit">Search</button>
    </form>
  )
}

export function DiscoverPage() {
  const [params, setParams] = useSearchParams()
  const skill = params.get('skill') ?? ''
  const minProficiency = parseProficiency(params.get('min_proficiency'))
  const location = parseOffice(params.get('location'))
  const available = parseAvailable(params.get('available'))
  const q = params.get('q') ?? ''
  const offset = parseOffset(params.get('offset'))

  const set = (key: string, value: string) => setParams(withParam(params, key, value))

  const skills = useApiQuery(['skills'], () => api.GET('/api/skills', { params: { query: {} } }))
  const skillNames = skills.data?.items.map((s) => s.name) ?? []
  // Keep a skill from the URL selectable even before the skill list has loaded.
  if (skill && !skillNames.includes(skill)) skillNames.push(skill)

  const query = useApiQuery(
    ['consultants', { skill, minProficiency, location, available, q, offset }],
    () =>
      api.GET('/api/consultants', {
        params: {
          query: {
            skill: skill || undefined,
            min_proficiency: minProficiency,
            location,
            available: available === undefined ? undefined : available === 'true',
            q: q || undefined,
            limit: PAGE_SIZE,
            offset,
          },
        },
      }),
  )

  return (
    <>
      <h2>Discover consultants</h2>
      <div className="filters">
        <label>
          Skill
          <select value={skill} onChange={(e) => set('skill', e.target.value)}>
            <option value="">Any skill</option>
            {skillNames.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
          <SkillsStatus query={skills} />
        </label>
        <label>
          Min proficiency
          <select
            value={minProficiency?.toString() ?? ''}
            onChange={(e) => set('min_proficiency', e.target.value)}
          >
            <option value="">Any</option>
            {[1, 2, 3, 4, 5].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
        <label>
          Location
          <select value={location ?? ''} onChange={(e) => set('location', e.target.value)}>
            <option value="">Anywhere</option>
            {OFFICES.map((o) => (
              <option key={o} value={o}>
                {o}
              </option>
            ))}
          </select>
        </label>
        <label>
          Availability
          <select value={available ?? ''} onChange={(e) => set('available', e.target.value)}>
            <option value="">Any</option>
            <option value="true">Available</option>
            <option value="false">Fully booked</option>
          </select>
        </label>
        <SearchBox key={q} initial={q} onSearch={(text) => set('q', text)} />
      </div>
      <section aria-label="Results">
        <QueryState
          query={query}
          what="consultants"
          emptyText="No consultants match these filters. Try removing one."
          isEmpty={(page) => page.items.length === 0 && page.total === 0 && page.offset === 0}
        >
          {(page) =>
            page.items.length === 0 ? (
              <EmptyPage
                total={page.total}
                limit={page.limit}
                offset={page.offset}
                onOffsetChange={(n) => set('offset', String(n))}
              />
            ) : (
              <>
                <p>{plural(page.total, 'consultant')}</p>
                <ul className="cards">
                  {page.items.map((c) => (
                    <li key={c.id}>
                      <Link to={`/consultants/${c.id}`}>{c.name}</Link>
                      <span className="meta">
                        {c.office} · {c.available ? 'available' : 'fully booked'}
                      </span>
                      <span className="meta">
                        {c.skills.map((s) => `${s.name} (${s.proficiency})`).join(', ')}
                      </span>
                      <div>
                        <ComingSoonButton
                          label="Request a session"
                          itemId="request-expert-session"
                          context={`with ${c.name}`}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
                <Pagination
                  total={page.total}
                  limit={page.limit}
                  offset={page.offset}
                  onOffsetChange={(n) => set('offset', String(n))}
                />
              </>
            )
          }
        </QueryState>
      </section>
    </>
  )
}
