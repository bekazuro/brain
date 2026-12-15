import { afterEach, describe, expect, it, vi } from 'vitest'
import { MAX_ANSWER_BYTES, readApi } from './api'
import { listTree, readRaw } from './github'

// An answer past my bound, streamed in 1 MiB chunks with no declared
// length: whole, it would be valid JSON, so only the bound refuses it.
function oversizedResponse(): Response {
  const encoder = new TextEncoder()
  const chunk = new Uint8Array(1024 * 1024).fill(97)
  let started = false
  let sent = 0
  const stream = new ReadableStream<Uint8Array>({
    pull(controller) {
      if (!started) {
        started = true
        controller.enqueue(encoder.encode('{"tree":[],"note":"'))
        return
      }
      if (sent <= MAX_ANSWER_BYTES) {
        sent += chunk.length
        controller.enqueue(chunk)
        return
      }
      controller.enqueue(encoder.encode('"}'))
      controller.close()
    },
  })
  return new Response(stream)
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('bounded answer read', () => {
  it('an answer past the bound is unavailable, not read whole', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => oversizedResponse()))
    await expect(readApi('/mind')).resolves.toBeUndefined()
    await expect(readRaw('tiny-terminal/brain', 'mind.md', 0)).resolves.toEqual({ status: 'unavailable' })
    await expect(listTree('tiny-terminal/brain', '', 0)).resolves.toEqual({ status: 'unavailable' })
  })

  it('a small answer still reads', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('{"note":"café"}', { headers: { 'content-type': 'application/json' } })),
    )
    await expect(readApi('/mind')).resolves.toEqual({ note: 'café' })
  })

  it('a small file and tree still read', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('hello')))
    await expect(readRaw('tiny-terminal/brain', 'mind.md', 0)).resolves.toEqual({ status: 'ok', text: 'hello' })
    vi.stubGlobal(
      'fetch',
      vi.fn(
        async () =>
          new Response(JSON.stringify({ tree: [{ path: 'a.ts', type: 'blob', mode: '100644' }], truncated: false })),
      ),
    )
    await expect(listTree('tiny-terminal/brain', '', 0)).resolves.toEqual({ status: 'ok', paths: ['a.ts'] })
  })
})
