import { useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { streamQuestion } from './api'
import { MarkdownAnswer } from './MarkdownAnswer'
import { SearchActivity } from './SearchActivity'
import type { ChatHistoryMessage, ChatTurn, ParsedMessage, ParsedStreamEvent } from './types'

const suggestions = [
  { icon: '✳', title: 'What is Librarian?', prompt: 'Without searching the knowledge base, use your role and tool descriptions to explain what Librarian is, its purpose, the tools available and how they help you find and cite evidence. Explain how users can inspect surfaced thinking, search queries and results, and graph visualizations. Summarize your key limits, and distinguish known capabilities from details you cannot verify.' },
  { icon: '⌕', title: 'Themes across the archive', prompt: 'What are three recurring themes in this knowledge base? Give a concrete example for each with its source filename, subject, and date when available. Make clear this is a representative sample, not an exhaustive ranking.' },
  { icon: '↗', title: 'Who organizes the most meetings?', prompt: 'Which five people organized the most meetings? Give each person’s count and one example meeting with its source filename. Calculate counts from the knowledge graph and note ties or coverage limits.' },
]

function readSnapshot(event: ParsedStreamEvent, current: ParsedMessage[]): ParsedMessage[] {
  if (Array.isArray(event.full_messages)) return event.full_messages
  return [...current, ...(event.messages || [])]
}

function updateTurn(turn: ChatTurn, event: ParsedStreamEvent): ChatTurn {
  const allMessages = readSnapshot(event, turn.activity)
  return {
    ...turn,
    activity: allMessages.filter((message) => message.type === 'reasoning' || message.type === 'tool_call' || message.type === 'tool_result'),
    answer: allMessages.filter((message) => message.type === 'answer').map((message) => {
      if (typeof message.content === 'string') return message.content
      if (Array.isArray(message.content)) return message.content.map(String).join('')
      return message.content == null ? '' : JSON.stringify(message.content)
    }).join(''),
  }
}

function ThinkingPanel({ turn }: { turn: ChatTurn }) {
  if (!turn.activity.length && !turn.streaming) return null
  return (
    <details className="thinking-panel">
      <summary>
        <span className={turn.streaming ? 'thinking-orb is-active' : 'thinking-orb'} aria-hidden="true">✳</span>
        <span>{turn.streaming ? 'Thinking' : 'Thinking'}</span>
        {turn.streaming && <span className="live-label">In progress</span>}
        <svg className="chevron" viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4" /></svg>
      </summary>
      <div className="thinking-content">
        <SearchActivity messages={turn.activity} streaming={turn.streaming} />
        {turn.streaming && !turn.activity.length && <p className="reasoning-copy">Working through your question…</p>}
      </div>
    </details>
  )
}

export type LibrarianChatProps = {
  title?: string
  apiUrl?: string
}

/** Embeddable chat surface for the Librarian RAG service. */
export function LibrarianChat({ title = 'Librarian', apiUrl }: LibrarianChatProps) {
  const [turns, setTurns] = useState<ChatTurn[]>([])
  const [question, setQuestion] = useState('')
  const [isSending, setIsSending] = useState(false)
  const [serviceError, setServiceError] = useState('')
  const [contextUsage, setContextUsage] = useState<{ used: number; limit: number } | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  useLayoutEffect(() => {
    const textarea = inputRef.current
    if (!textarea) return

    const resizeTextarea = () => {
      const maxHeight = Math.min(220, Math.floor(window.innerHeight * 0.32))
      textarea.style.height = 'auto'
      textarea.style.height = `${Math.min(textarea.scrollHeight, maxHeight)}px`
      textarea.style.overflowY = textarea.scrollHeight > maxHeight ? 'auto' : 'hidden'
    }

    resizeTextarea()
    window.addEventListener('resize', resizeTextarea)
    return () => window.removeEventListener('resize', resizeTextarea)
  }, [question])

  const submitQuestion = async (value: string) => {
    const cleanQuestion = value.trim()
    if (!cleanQuestion || isSending) return

    const id = crypto.randomUUID()
    const turn: ChatTurn = { id, question: cleanQuestion, activity: [], answer: '', streaming: true }
    setTurns((current) => [...current, turn])
    setQuestion('')
    setIsSending(true)
    setServiceError('')
    setContextUsage(null)
    requestAnimationFrame(() => scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' }))

    const history: ChatHistoryMessage[] = turns
      .filter((previous) => previous.answer && !previous.error)
      .slice(-20)
      .flatMap((previous) => [
        { role: 'user' as const, content: previous.question },
        { role: 'assistant' as const, content: previous.answer },
      ])

    const applyEvent = (event: ParsedStreamEvent) => {
      setTurns((current) => current.map((item) => item.id === id ? updateTurn(item, event) : item))
      const usedTokens = event.token_usage?.input_tokens
      const tokenLimit = event.context_window_tokens
      if (typeof usedTokens === 'number' && usedTokens > 0 && typeof tokenLimit === 'number') {
        setContextUsage((current) => ({
          used: Math.max(current?.used ?? 0, usedTokens),
          limit: tokenLimit,
        }))
      }
      requestAnimationFrame(() => scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' }))
    }

    try {
      await streamQuestion(cleanQuestion, history, applyEvent, apiUrl)
      setTurns((current) => current.map((item) => item.id === id ? { ...item, streaming: false } : item))
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Something went wrong while contacting Librarian.'
      setTurns((current) => current.map((item) => item.id === id ? { ...item, streaming: false, error: message } : item))
      setServiceError(message)
    } finally {
      setIsSending(false)
      inputRef.current?.focus()
    }
  }

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    void submitQuestion(question)
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      void submitQuestion(question)
    }
  }

  const startNewChat = () => {
    if (isSending) return
    setTurns([])
    setServiceError('')
    setContextUsage(null)
    inputRef.current?.focus()
  }

  return (
    <div className="librarian-service">
      <header className="topbar">
        <div className="service-heading">
          <span className="service-icon" aria-hidden="true">✳</span>
          <div><h1>{title}</h1><p>Knowledge assistant</p></div>
        </div>
        <div className="topbar-actions">
          <span className="connection-status"><span />Ready</span>
          <button className="new-chat-button" type="button" onClick={startNewChat} disabled={isSending}>
            <span aria-hidden="true">＋</span> New chat
          </button>
        </div>
      </header>

      <div className="chat-scroll" ref={scrollRef}>
        {turns.length === 0 ? (
          <section className="welcome-panel">
            <div className="welcome-glyph" aria-hidden="true"><span>✳</span></div>
            <p className="eyebrow">YOUR KNOWLEDGE, CONNECTED</p>
            <h2>What would you like<br />to know?</h2>
            <p className="welcome-description">Ask a question and I’ll find the useful threads across your knowledge base.</p>
            <div className="suggestion-grid">
              {suggestions.map((suggestion) => (
                <button className="suggestion-card" type="button" key={suggestion.title} onClick={() => void submitQuestion(suggestion.prompt)}>
                  <span className="suggestion-icon" aria-hidden="true">{suggestion.icon}</span>
                  <span><strong>{suggestion.title}</strong><small>{suggestion.prompt}</small></span>
                  <span className="suggestion-arrow" aria-hidden="true">↗</span>
                </button>
              ))}
            </div>
          </section>
        ) : (
          <section className="conversation" aria-label="Conversation">
            {turns.map((turn) => (
              <article className="turn" key={turn.id}>
                <div className="user-message"><span className="avatar user-avatar">Y</span><p>{turn.question}</p></div>
                <div className="assistant-message">
                  <span className="avatar assistant-avatar" aria-hidden="true">✳</span>
                  <div className="assistant-body">
                    <div className="assistant-name">Librarian</div>
                    <ThinkingPanel turn={turn} />
                    {turn.answer ? <div className="answer-copy"><MarkdownAnswer content={turn.answer} /></div> : turn.streaming && <div className="answer-placeholder"><span className="typing-indicator"><i /><i /><i /></span><span>Putting it together…</span></div>}
                    {turn.error && <div className="inline-error">{turn.error}</div>}
                  </div>
                </div>
              </article>
            ))}
          </section>
        )}
      </div>

      <div className="composer-wrap">
        {serviceError && <p className="composer-error" role="status">{serviceError}</p>}
        <div className="context-usage" aria-live="polite">
          {contextUsage ? (
            <>
              <span>Peak request context</span>
              <strong>{contextUsage.used.toLocaleString()} used this response</strong>
              <span>·</span>
              <strong>{Math.max(0, contextUsage.limit - contextUsage.used).toLocaleString()} headroom</strong>
              <span className="context-usage-limit">of {contextUsage.limit.toLocaleString()} tokens</span>
            </>
          ) : (
            <span>Peak request context appears after a response</span>
          )}
        </div>
        <form className="composer" onSubmit={handleSubmit}>
          <textarea
            ref={inputRef}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything about your knowledge base…"
            aria-label="Ask Librarian a question"
            rows={1}
            disabled={isSending}
          />
          <div className="composer-footer">
            <span className="composer-hint">Answers are grounded in your knowledge base</span>
            <div className="composer-actions">
              <span className="keyboard-hint">↵ to send</span>
              <button className="send-button" type="submit" aria-label="Send question" disabled={!question.trim() || isSending}>
                {isSending ? <span className="send-spinner" /> : <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 15V4m0 0L5.5 8.5M10 4l4.5 4.5" /></svg>}
              </button>
            </div>
          </div>
        </form>
        <p className="disclaimer">Librarian can make mistakes. Check important details against the source.</p>
      </div>
    </div>
  )
}