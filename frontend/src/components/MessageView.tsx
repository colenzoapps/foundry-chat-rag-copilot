import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { Message } from '../state/chat'
import { cleanAnswer } from '../state/text'
import { RouteLine } from './RouteLine'
import { Sources } from './Sources'

export function Question({ message }: { message: Message }) {
  return <p className="question">{message.text}</p>
}

export function Answer({ message }: { message: Message }) {
  const text = cleanAnswer(message.text)
  const toolActive = message.tools.some((t) => t.state === 'searching')
  const thinking = message.streaming && !text && !toolActive

  return (
    <div className={`answer${message.streaming ? ' answer--streaming' : ''}`}>
      <RouteLine tools={message.tools} thinking={thinking} />
      {text && (
        <div className="answer__body" aria-live={message.streaming ? 'polite' : undefined}>
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              a: ({ node: _node, ...props }) => <a {...props} target="_blank" rel="noreferrer" />,
            }}
          >
            {text}
          </ReactMarkdown>
        </div>
      )}
      {message.error && (
        <p className="inline-error" role="alert">
          {message.error}
        </p>
      )}
      {!message.streaming && <Sources citations={message.citations} />}
    </div>
  )
}
