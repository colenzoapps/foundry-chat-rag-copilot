import type { Citation, ToolStatus } from '../api/client'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  text: string
  tools: ToolStatus[]
  citations: Citation[]
  error?: string
  streaming: boolean
}

export interface ChatState {
  messages: Message[]
  previousResponseId?: string
  /** Bumped on reset so late events from an aborted stream are ignored. */
  conversationId: number
}

export type ChatAction =
  | { type: 'send'; text: string }
  | { type: 'sse'; conversationId: number; event: string; data: unknown }
  | { type: 'reset' }
  | { type: 'stop' }

export const initialChatState: ChatState = { messages: [], conversationId: 0 }

let nextId = 0
const newId = () => `m${++nextId}`

function updateLastAssistant(state: ChatState, fn: (m: Message) => Message): ChatState {
  const i = state.messages.length - 1
  if (i < 0 || state.messages[i].role !== 'assistant') return state
  const messages = state.messages.slice()
  messages[i] = fn(messages[i])
  return { ...state, messages }
}

export function chatReducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case 'send':
      return {
        ...state,
        messages: [
          ...state.messages,
          { id: newId(), role: 'user', text: action.text, tools: [], citations: [], streaming: false },
          { id: newId(), role: 'assistant', text: '', tools: [], citations: [], streaming: true },
        ],
      }

    case 'stop':
      return updateLastAssistant(state, (m) => ({ ...m, streaming: false }))

    case 'reset':
      return { messages: [], previousResponseId: undefined, conversationId: state.conversationId + 1 }

    case 'sse': {
      if (action.conversationId !== state.conversationId) return state
      const d = action.data as Record<string, unknown>
      switch (action.event) {
        case 'delta':
          return updateLastAssistant(state, (m) => ({ ...m, text: m.text + String(d.text ?? '') }))
        case 'status': {
          const status = d as unknown as ToolStatus
          return updateLastAssistant(state, (m) => ({
            ...m,
            tools: [...m.tools.filter((t) => t.tool !== status.tool), status],
          }))
        }
        case 'citation':
          return updateLastAssistant(state, (m) => ({ ...m, citations: [...m.citations, d as unknown as Citation] }))
        case 'done':
          return {
            ...updateLastAssistant(state, (m) => ({ ...m, streaming: false })),
            previousResponseId: String(d.response_id),
          }
        case 'error':
          return updateLastAssistant(state, (m) => ({ ...m, streaming: false, error: String(d.message ?? 'Something went wrong') }))
        default:
          return state
      }
    }
  }
}
