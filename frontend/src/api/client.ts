import { parseSSE, type SSEMessage } from './sse'

export type ToolName = 'web_search' | 'file_search'

export interface ToolStatus {
  tool: ToolName
  state: 'searching' | 'done'
}

export type Citation =
  | { kind: 'url'; url: string; title: string }
  | { kind: 'file'; file_id: string; filename: string }

export interface KBFile {
  id: string
  filename: string
  status: string
  bytes: number
}

export interface Knowledge {
  storeName: string
  files: KBFile[]
}

export interface Health {
  configOk: boolean
  authOk: boolean
  model: string
  storeName: string
}

export interface ChatInput {
  message: string
  previousResponseId?: string
  webSearch: boolean
  fileSearch: boolean
}

async function errorFrom(res: Response): Promise<Error> {
  try {
    const body = await res.json()
    if (typeof body?.detail === 'string') return new Error(body.detail)
  } catch {
    /* fall through */
  }
  return new Error(`Request failed (${res.status})`)
}

export async function streamChat(
  input: ChatInput,
  onEvent: (e: SSEMessage) => void,
  signal: AbortSignal,
): Promise<void> {
  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message: input.message,
      previous_response_id: input.previousResponseId ?? null,
      web_search: input.webSearch,
      file_search: input.fileSearch,
    }),
    signal,
  })
  if (!res.ok || !res.body) throw await errorFrom(res)
  for await (const event of parseSSE(res.body)) onEvent(event)
}

function toKnowledge(body: { store_name: string; files: KBFile[] }): Knowledge {
  return { storeName: body.store_name, files: body.files }
}

export async function listKnowledge(): Promise<Knowledge> {
  const res = await fetch('/api/knowledge')
  if (!res.ok) throw await errorFrom(res)
  return toKnowledge(await res.json())
}

export async function uploadKnowledge(files: File[]): Promise<Knowledge> {
  const form = new FormData()
  files.forEach((f) => form.append('files', f))
  const res = await fetch('/api/knowledge', { method: 'POST', body: form })
  if (!res.ok) throw await errorFrom(res)
  return toKnowledge(await res.json())
}

export async function deleteKnowledge(id: string): Promise<Knowledge> {
  const res = await fetch(`/api/knowledge/${encodeURIComponent(id)}`, { method: 'DELETE' })
  if (!res.ok) throw await errorFrom(res)
  return toKnowledge(await res.json())
}

export async function getHealth(): Promise<Health> {
  const res = await fetch('/api/health')
  if (!res.ok) throw await errorFrom(res)
  const b = await res.json()
  return { configOk: b.config_ok, authOk: b.auth_ok, model: b.model, storeName: b.store_name }
}
