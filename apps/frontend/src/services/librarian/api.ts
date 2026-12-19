import type { ChatHistoryMessage, ParsedStreamEvent } from './types'

const apiBase = (import.meta.env.VITE_LIBRARIAN_API_URL || '/api').replace(/\/$/, '')

function parseFrame(frame: string): { event: string; data: string } | null {
  let event = 'message'
  const data: string[] = []

  for (const line of frame.split(/\r?\n/)) {
    if (line.startsWith('event:')) event = line.slice(6).trim()
    if (line.startsWith('data:')) data.push(line.slice(5).trimStart())
  }

  return data.length ? { event, data: data.join('\n') } : null
}

export async function streamQuestion(
  question: string,
  history: ChatHistoryMessage[],
  onEvent: (event: ParsedStreamEvent) => void,
  endpoint = apiBase,
  signal?: AbortSignal,
) {
  const response = await fetch(`${endpoint.replace(/\/$/, '')}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({ question, history }),
    signal,
  })

  if (!response.ok) {
    throw new Error(`Librarian request failed (${response.status}).`)
  }
  if (!response.body) throw new Error('This browser cannot read the response stream.')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let pending = ''

  const dispatch = (frame: string) => {
    const parsed = parseFrame(frame)
    if (!parsed) return

    let payload: ParsedStreamEvent
    try {
      payload = JSON.parse(parsed.data) as ParsedStreamEvent
    } catch {
      throw new Error('The Librarian returned an unreadable stream event.')
    }

    if (parsed.event === 'error' || payload.event_type === 'error' || payload.error) {
      throw new Error(payload.message || payload.error || 'The response could not be completed.')
    }
    onEvent({ ...payload, event_type: payload.event_type || parsed.event })
  }

  try {
    while (true) {
      const { value, done } = await reader.read()
      pending += decoder.decode(value, { stream: !done })
      const frames = pending.split(/\r?\n\r?\n/)
      pending = frames.pop() || ''
      for (const frame of frames) dispatch(frame)
      if (done) break
    }
    if (pending.trim()) dispatch(pending)
  } finally {
    reader.releaseLock()
  }
}