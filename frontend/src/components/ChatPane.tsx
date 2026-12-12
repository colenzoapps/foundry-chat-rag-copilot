import { useEffect, useRef } from 'react'
import type { Message } from '../state/chat'
import { Composer } from './Composer'
import { EmptyState } from './EmptyState'
import { Answer, Question } from './MessageView'

interface Props {
  messages: Message[]
  streaming: boolean
  onSend: (text: string) => void
  onStop: () => void
}

export function ChatPane({ messages, streaming, onSend, onStop }: Props) {
  const scroller = useRef<HTMLDivElement>(null)

  // Follow the stream, unless the reader has scrolled up.
  useEffect(() => {
    const el = scroller.current
    if (!el) return
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 160
    if (nearBottom) el.scrollTop = el.scrollHeight
  }, [messages])

  return (
    <main className="chat">
      <div className="chat__scroll" ref={scroller}>
        <div className="chat__column">
          {messages.length === 0 ? (
            <EmptyState onPick={onSend} />
          ) : (
            messages.map((m) =>
              m.role === 'user' ? <Question key={m.id} message={m} /> : <Answer key={m.id} message={m} />,
            )
          )}
        </div>
      </div>
      <div className="chat__composer">
        <div className="chat__column">
          <Composer streaming={streaming} onSend={onSend} onStop={onStop} />
        </div>
      </div>
    </main>
  )
}
