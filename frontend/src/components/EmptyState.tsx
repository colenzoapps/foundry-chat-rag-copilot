import { CANDIDATE_NAME, STARTER_PROMPTS } from '../config/prompts'

export function EmptyState({ onPick }: { onPick: (prompt: string) => void }) {
  return (
    <div className="empty">
      <h2 className="empty__title">Ask anything about {CANDIDATE_NAME}'s experience.</h2>
      <p className="empty__lede">
        Answers come from the uploaded CV and, with web search on, the live web. Each answer
        lists the sources it used.
      </p>
      <h3 className="empty__try">Try one of these</h3>
      <ul className="starters">
        {STARTER_PROMPTS.map((p) => (
          <li key={p}>
            <button type="button" className="starter" onClick={() => onPick(p)}>
              {p}
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
