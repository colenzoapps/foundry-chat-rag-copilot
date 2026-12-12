import { describe, expect, it } from 'vitest'
import { chatReducer, initialChatState, type ChatState } from './chat'

const sent = (): ChatState => chatReducer(initialChatState, { type: 'send', text: 'Hello' })
const sse = (s: ChatState, event: string, data: unknown) =>
  chatReducer(s, { type: 'sse', conversationId: s.conversationId, event, data })
const last = (s: ChatState) => s.messages[s.messages.length - 1]

describe('chatReducer', () => {
  it('send appends user + streaming assistant message', () => {
    const s = sent()
    expect(s.messages.map((m) => [m.role, m.text, m.streaming])).toEqual([
      ['user', 'Hello', false],
      ['assistant', '', true],
    ])
  })

  it('delta appends text to last assistant message', () => {
    const s = sse(sse(sent(), 'delta', { text: 'Hi ' }), 'delta', { text: 'there' })
    expect(last(s).text).toBe('Hi there')
  })

  it('status upserts tool chip by tool name', () => {
    let s = sse(sent(), 'status', { tool: 'web_search', state: 'searching' })
    s = sse(s, 'status', { tool: 'web_search', state: 'searching' })
    s = sse(s, 'status', { tool: 'web_search', state: 'done' })
    expect(last(s).tools).toEqual([{ tool: 'web_search', state: 'done' }])
  })

  it('citation is appended', () => {
    const c = { kind: 'url', url: 'https://a.com', title: 'A' }
    expect(last(sse(sent(), 'citation', c)).citations).toEqual([c])
  })

  it('done sets previousResponseId and streaming false', () => {
    const s = sse(sent(), 'done', { response_id: 'resp_1' })
    expect(s.previousResponseId).toBe('resp_1')
    expect(last(s).streaming).toBe(false)
  })

  it('error sets message.error and streaming false', () => {
    const s = sse(sent(), 'error', { message: 'Run az login' })
    expect(last(s).error).toBe('Run az login')
    expect(last(s).streaming).toBe(false)
  })

  it('reset clears messages and previousResponseId and increments conversationId', () => {
    const before = sse(sent(), 'done', { response_id: 'resp_1' })
    const s = chatReducer(before, { type: 'reset' })
    expect(s.messages).toEqual([])
    expect(s.previousResponseId).toBeUndefined()
    expect(s.conversationId).toBe(before.conversationId + 1)
  })

  it('sse events with stale conversationId are ignored', () => {
    const old = sent()
    const fresh = chatReducer(old, { type: 'reset' })
    const s = chatReducer(fresh, { type: 'sse', conversationId: old.conversationId, event: 'delta', data: { text: 'late' } })
    expect(s).toBe(fresh)
  })
})

describe('chatReducer stop', () => {
  it('stop ends streaming without an error and keeps text', () => {
    const s0 = sse(sent(), 'delta', { text: 'Partial' })
    const s = chatReducer(s0, { type: 'stop' })
    expect(last(s).streaming).toBe(false)
    expect(last(s).error).toBeUndefined()
    expect(last(s).text).toBe('Partial')
  })
})
