import type { ToolStatus } from '../api/client'

const LABELS: Record<ToolStatus['tool'], Record<ToolStatus['state'], string>> = {
  web_search: { searching: 'Searching the web', done: 'Searched the web' },
  file_search: { searching: 'Reading your documents', done: 'Read your documents' },
}

interface Props {
  tools: ToolStatus[]
  thinking: boolean
}

/** The steps the model took, drawn as stations on a line. */
export function RouteLine({ tools, thinking }: Props) {
  if (tools.length === 0 && !thinking) return null
  return (
    <ol className="route" aria-label="Steps taken">
      {tools.map((t) => (
        <li key={t.tool} className={`station station--${t.state === 'searching' ? 'active' : 'done'}`}>
          {LABELS[t.tool][t.state]}
        </li>
      ))}
      {thinking && <li className="station station--active">Thinking</li>}
    </ol>
  )
}
