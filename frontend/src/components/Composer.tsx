import { useState, type KeyboardEvent } from 'react'
import { CANDIDATE_NAME } from '../config/prompts'

interface Props {
  streaming: boolean
  onSend: (text: string) => void
  onStop: () => void
}

export function Composer({ streaming, onSend, onStop }: Props) {
  const [text, setText] = useState('')

  const submit = () => {
    const value = text.trim()
    if (!value || streaming) return
    onSend(value)
    setText('')
  }

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <form
      className="composer"
      onSubmit={(e) => {
        e.preventDefault()
        submit()
      }}
    >
      <label htmlFor="composer-input" className="visually-hidden">
        Your question
      </label>
      <textarea
        id="composer-input"
        className="composer__input"
        rows={1}
        placeholder={`Ask a question about ${CANDIDATE_NAME}`}
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={onKeyDown}
      />
      {streaming ? (
        <button type="button" className="button button--quiet" onClick={onStop}>
          Stop
        </button>
      ) : (
        <button type="submit" className="button button--primary" disabled={!text.trim()}>
          Ask
        </button>
      )}
    </form>
  )
}
