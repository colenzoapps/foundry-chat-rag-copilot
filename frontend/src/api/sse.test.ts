import { describe, expect, it } from 'vitest'
import { parseSSE } from './sse'

function streamOf(chunks: string[]): ReadableStream<Uint8Array> {
  const enc = new TextEncoder()
  return new ReadableStream({
    start(controller) {
      chunks.forEach((c) => controller.enqueue(enc.encode(c)))
      controller.close()
    },
  })
}

async function collect(body: ReadableStream<Uint8Array>) {
  const out = []
  for await (const e of parseSSE(body)) out.push(e)
  return out
}

describe('parseSSE', () => {
  it('yields events split across chunks', async () => {
    const events = await collect(
      streamOf([
        'event: delta\ndata: {"te',
        'xt":"Hi"}\n\nevent: done\ndata: {"response_id":"resp_1"}\n\n',
      ]),
    )
    expect(events).toEqual([
      { event: 'delta', data: { text: 'Hi' } },
      { event: 'done', data: { response_id: 'resp_1' } },
    ])
  })

  it('handles a multi-byte character split across chunks', async () => {
    const bytes = new TextEncoder().encode('event: delta\ndata: {"text":"é"}\n\n')
    const cut = bytes.indexOf(0xc3) + 1
    const body = new ReadableStream<Uint8Array>({
      start(c) {
        c.enqueue(bytes.slice(0, cut))
        c.enqueue(bytes.slice(cut))
        c.close()
      },
    })
    expect(await collect(body)).toEqual([{ event: 'delta', data: { text: 'é' } }])
  })
})
