import { lazy, Suspense, useState } from 'react'
import type { ParsedMessage } from './types'

const Neo4jGraphView = lazy(() => import('../graph/Neo4jGraphView').then((module) => ({ default: module.Neo4jGraphView })))

type ActivityEntry =
  | { kind: 'reasoning'; key: string; message: ParsedMessage }
  | { kind: 'tool'; key: string; message: ParsedMessage; result?: ParsedMessage }
  | { kind: 'result'; key: string; message: ParsedMessage }

type SearchDefinition = { title: string; graph: boolean }

const searchTools: Record<string, SearchDefinition> = {
  query_search: { title: 'Query Search', graph: true },
  hybrid_search: { title: 'Hybrid Search', graph: false },
  vector_search: { title: 'Vector Search', graph: false },
  full_text_search: { title: 'Full-text Search', graph: false },
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
}

function parseContent(content: unknown): unknown {
  if (typeof content !== 'string') return content
  try {
    return JSON.parse(content) as unknown
  } catch {
    return content
  }
}

function formatContent(content: unknown): string {
  const parsed = parseContent(content)
  if (typeof parsed === 'string') return parsed
  if (parsed == null) return ''
  return JSON.stringify(parsed, null, 2)
}

function toolArguments(message: ParsedMessage): Record<string, unknown> {
  const parsed = parseContent(message.content)
  if (isRecord(parsed)) return parsed
  if (typeof parsed === 'string') return { query: parsed }
  return {}
}

function getToolName(message: ParsedMessage) {
  return message.name?.toLowerCase().replaceAll('-', '_') || 'tool'
}

function makeActivityEntries(messages: ParsedMessage[]): ActivityEntry[] {
  const resultsByCallId = new Map<string, ParsedMessage>()
  const pairedResults = new Set<ParsedMessage>()
  for (const message of messages) {
    if (message.type === 'tool_result' && message.tool_call_id) {
      resultsByCallId.set(message.tool_call_id, message)
    }
  }
  for (const message of messages) {
    if (message.type === 'tool_call' && message.id) {
      const result = resultsByCallId.get(message.id)
      if (result) pairedResults.add(result)
    }
  }

  const entries: ActivityEntry[] = []

  messages.forEach((message, index) => {
    const key = `${message.type}-${message.id || message.tool_call_id || index}`
    if (message.type === 'reasoning') {
      entries.push({ kind: 'reasoning', key, message })
      return
    }
    if (message.type === 'tool_call') {
      const result = message.id ? resultsByCallId.get(message.id) : undefined
      entries.push({ kind: 'tool', key, message, result })
      return
    }
    if (message.type === 'tool_result' && !pairedResults.has(message)) {
      entries.push({ kind: 'result', key, message })
    }
  })

  return entries
}

function humanizeKey(key: string) {
  return key.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function PropertyValue({ value }: { value: unknown }) {
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    return <span>{String(value)}</span>
  }
  return <pre className="search-property-code">{formatContent(value)}</pre>
}

function SearchResultCard({ item, index }: { item: unknown; index: number }) {
  if (!isRecord(item)) {
    return <article className="search-result-card"><strong>Result {index + 1}</strong><PropertyValue value={item} /></article>
  }

  const heading = item.subject ?? item.title ?? item.name ?? item.file_name
  const body = item.body ?? item.content ?? item.text ?? item.summary
  const properties = Object.entries(item).filter(([key]) => !['body', 'content', 'text', 'summary', 'raw_text', 'embedding'].includes(key))

  return (
    <article className="search-result-card">
      <div className="search-result-title-row">
        <strong>{typeof heading === 'string' ? heading : `Result ${index + 1}`}</strong>
        {typeof item.score === 'number' && <span className="result-score">{item.score.toFixed(2)}</span>}
      </div>
      {typeof body === 'string' && <p className="search-result-body">{body}</p>}
      {properties.length > 0 && (
        <dl className="search-result-properties">
          {properties.map(([key, value]) => (
            <div key={key}><dt>{humanizeKey(key)}</dt><dd><PropertyValue value={value} /></dd></div>
          ))}
        </dl>
      )}
    </article>
  )
}

function SearchResultsContent({ result, showGraph, query }: { result?: ParsedMessage; showGraph: boolean; query: string }) {
  if (!result) return <p className="search-pending">Waiting for the search results…</p>

  const payload = parseContent(result.content)
  const rows = Array.isArray(payload)
    ? payload
    : isRecord(payload) && Array.isArray(payload.data)
      ? payload.data
      : payload == null || payload === ''
        ? []
        : [payload]
  const notifications = isRecord(payload) && Array.isArray(payload.notifications) ? payload.notifications : []

  return (
    <div className="search-results-content">
      {showGraph && <GraphDisclosure data={rows} query={query} />}
      {notifications.length > 0 && <p className="query-notifications">{notifications.map(String).join(' · ')}</p>}
      {rows.length > 0 ? (
        showGraph ? (
          <details className="search-result-rows">
            <summary>
              <span className="nested-caret" aria-hidden="true">▸</span>
              <span>Returned records</span>
              <span className="result-count">{rows.length}</span>
              <span className="result-toggle">View rows</span>
            </summary>
            <div className="search-result-list">
              {rows.map((item, index) => <SearchResultCard key={index} item={item} index={index} />)}
            </div>
          </details>
        ) : (
          <div className="search-result-list">
            {rows.map((item, index) => <SearchResultCard key={index} item={item} index={index} />)}
          </div>
        )
      ) : typeof payload === 'string' && payload ? (
        <pre className="search-raw-result">{payload}</pre>
      ) : (
        <p className="search-pending">No results returned.</p>
      )}
    </div>
  )
}

function GraphDisclosure({ data, query }: { data: unknown; query: string }) {
  const [isOpen, setIsOpen] = useState(true)

  return (
    <details className="graph-disclosure" open onToggle={(event) => setIsOpen(event.currentTarget.open)}>
      <summary><span className="nested-caret" aria-hidden="true">▸</span><span>Graph Visualization</span></summary>
      {isOpen && (
        <div className="graph-disclosure-content">
          <Suspense fallback={<p className="graph-empty">Loading graph renderer…</p>}>
            <Neo4jGraphView data={data} query={query} />
          </Suspense>
        </div>
      )}
    </details>
  )
}

function SearchOperation({ message, result, streaming }: { message: ParsedMessage; result?: ParsedMessage; streaming: boolean }) {
  const [resultsOpen, setResultsOpen] = useState(false)
  const toolName = getToolName(message)
  const definition = searchTools[toolName]
  const args = toolArguments(message)
  const query = args.query ?? args.search_query
  const topK = args.top_k ?? args.topK ?? (toolName === 'query_search' ? 10 : undefined)
  const extraProperties = Object.entries(args).filter(([key]) => !['query', 'search_query', 'top_k', 'topK'].includes(key))
  const resultPayload = result ? parseContent(result.content) : undefined
  const resultRows = Array.isArray(resultPayload)
    ? resultPayload.length
    : isRecord(resultPayload) && Array.isArray(resultPayload.data)
      ? resultPayload.data.length
      : undefined
  const statusLabel = result ? 'Complete' : streaming ? 'Searching' : 'No result'

  return (
    <details className="search-operation" open>
      <summary>
        <span className="tool-dot" />
        <strong>{definition.title}</strong>
        {topK != null && <span className="search-top-k">Top K · {String(topK)}</span>}
        <span className="search-state">{statusLabel}</span>
        <svg className="chevron" viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4" /></svg>
      </summary>
      <div className="search-operation-body">
        <dl className="search-parameters">
          {query != null && <div className="search-query-property"><dt>Query</dt><dd><PropertyValue value={query} /></dd></div>}
          {topK != null && <div><dt>Top K</dt><dd><PropertyValue value={topK} /></dd></div>}
          {extraProperties.map(([key, value]) => <div key={key}><dt>{humanizeKey(key)}</dt><dd><PropertyValue value={value} /></dd></div>)}
        </dl>
        <details className="search-results-disclosure" onToggle={(event) => setResultsOpen(event.currentTarget.open)}>
          <summary>
            <span className="nested-caret" aria-hidden="true">▸</span>
            <span>{definition.title} Results</span>
            {resultRows != null && <span className="result-count">{resultRows}</span>}
            <span className="result-toggle">{result ? 'View results' : 'Waiting'}</span>
          </summary>
          <div className="search-results-body">
            {resultsOpen && <SearchResultsContent result={result} showGraph={definition.graph} query={typeof query === 'string' ? query : ''} />}
          </div>
        </details>
      </div>
    </details>
  )
}

function GenericToolOperation({ message, result, streaming }: { message: ParsedMessage; result?: ParsedMessage; streaming: boolean }) {
  return (
    <details className="generic-tool-operation">
      <summary><span className="tool-dot" /><strong>{message.name?.replaceAll('_', ' ') || 'Tool'}</strong><span className="search-state">{result ? 'Complete' : streaming ? 'Running' : 'No result'}</span></summary>
      <div className="generic-tool-body">
        <div className="generic-tool-section"><span>Input</span><pre>{formatContent(message.content)}</pre></div>
        <details className="generic-tool-result">
          <summary><span>Tool Result</span><span className="result-toggle">{result ? 'View result' : 'Waiting'}</span></summary>
          {result && <pre>{formatContent(result.content)}</pre>}
        </details>
      </div>
    </details>
  )
}

function OrphanToolResult({ message }: { message: ParsedMessage }) {
  return (
    <details className="generic-tool-result orphan-tool-result">
      <summary><span>{message.name?.replaceAll('_', ' ') || 'Tool'} Result</span><span className="result-toggle">View result</span></summary>
      <pre>{formatContent(message.content)}</pre>
    </details>
  )
}

export function SearchActivity({ messages, streaming }: { messages: ParsedMessage[]; streaming: boolean }) {
  return (
    <div className="activity-timeline">
      {makeActivityEntries(messages).map((entry) => {
        if (entry.kind === 'reasoning') return <p className="reasoning-copy" key={entry.key}>{formatContent(entry.message.content)}</p>
        if (entry.kind === 'result') return <OrphanToolResult key={entry.key} message={entry.message} />
        const definition = searchTools[getToolName(entry.message)]
        return definition
          ? <SearchOperation key={entry.key} message={entry.message} result={entry.result} streaming={streaming} />
          : <GenericToolOperation key={entry.key} message={entry.message} result={entry.result} streaming={streaming} />
      })}
    </div>
  )
}