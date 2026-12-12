import type { Citation } from '../api/client'

function domainOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return url
  }
}

export function Sources({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) return null
  return (
    <section className="sources" aria-label="Sources">
      <h3 className="sources__heading">Sources</h3>
      <ol className="sources__list">
        {citations.map((c) =>
          c.kind === 'url' ? (
            <li key={c.url} className="source">
              <a href={c.url} target="_blank" rel="noreferrer">
                <img
                  className="source__icon"
                  src={`https://www.google.com/s2/favicons?domain=${domainOf(c.url)}&sz=32`}
                  alt=""
                  width={16}
                  height={16}
                />
                <span className="source__title">{c.title}</span>
                <span className="source__meta">{domainOf(c.url)}</span>
              </a>
            </li>
          ) : (
            <li key={c.file_id} className="source">
              <span className="source__doc">
                <svg className="source__icon" viewBox="0 0 16 16" aria-hidden="true">
                  <path d="M4 1.5h5L12.5 5v9.5h-8.5z" fill="none" stroke="currentColor" strokeWidth="1.3" />
                  <path d="M9 1.5V5h3.5" fill="none" stroke="currentColor" strokeWidth="1.3" />
                </svg>
                <span className="source__title">{c.filename}</span>
                <span className="source__meta">Your documents</span>
              </span>
            </li>
          ),
        )}
      </ol>
    </section>
  )
}
