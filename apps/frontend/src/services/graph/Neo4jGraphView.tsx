import { InteractiveNvlWrapper } from '@neo4j-nvl/react'
import type { Node as NvlNode, NVL, Relationship as NvlRelationship } from '@neo4j-nvl/base'
import type { MouseEventCallbacks } from '@neo4j-nvl/react'
import { useMemo, useRef, useState } from 'react'

type JsonRecord = Record<string, unknown>
type GraphNode = NvlNode & { id: string; caption: string; color: string; size: number; labels: string[]; properties: JsonRecord; inferred?: boolean }
type GraphRelationship = NvlRelationship & { id: string; from: string; to: string; type: string; caption: string; properties: JsonRecord; inferred?: boolean }
type GraphSelection = { kind: 'node'; id: string } | { kind: 'relationship'; id: string }

const nodeColors = ['#5d927a', '#7b8db0', '#bc8955', '#8e75a4', '#508a9b', '#a96f77']

function isRecord(value: unknown): value is JsonRecord {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
}

function readable(value: unknown): string | undefined {
  if (typeof value === 'string' || typeof value === 'number') return String(value)
  return undefined
}

function colorFor(label: string) {
  let hash = 0
  for (const character of label) hash = (hash * 31 + character.charCodeAt(0)) | 0
  return nodeColors[Math.abs(hash) % nodeColors.length]
}

function addInferredRowGraph(
  rows: unknown[],
  query: string,
  nodes: Map<string, GraphNode>,
  relationships: Map<string, GraphRelationship>,
) {
  const relationshipTypes = [...query.matchAll(/\[\s*(?:[A-Za-z_]\w*\s*)?:\s*([A-Za-z_]\w*)/g)]
    .map((match) => match[1])
  const rootName = query.match(/\{\s*name\s*:\s*['"]([^'"]+)['"]/i)?.[1]
    || query.match(/\b[A-Za-z_]\w*\.name\s*=\s*['"]([^'"]+)['"]/i)?.[1]
  const queryRelationship = relationshipTypes.at(-1) || 'RELATED_TO'

  const addNode = (label: string, value: string, idValue = value, properties: JsonRecord = {}) => {
    const id = `${label.toLowerCase()}:${idValue}`
    const existing = nodes.get(id)
    nodes.set(id, {
      ...existing,
      id,
      caption: existing?.caption || value,
      color: existing?.color || colorFor(label),
      size: existing?.size || 24,
      labels: existing?.labels.length ? existing.labels : [label],
      properties: { ...existing?.properties, ...properties },
      inferred: true,
    })
    return id
  }

  rows.forEach((row, rowIndex) => {
    if (!isRecord(row)) return
    const entries = Object.entries(row)
    const findValue = (pattern: RegExp) => entries.find(([key, value]) => pattern.test(key) && readable(value)?.trim())
    const relationEntry = findValue(/^(rel|relationship|relation|type)$/i)
    const relation = (relationEntry ? readable(relationEntry[1]) : undefined) || queryRelationship

    const docEntry = findValue(/^(doc|document|file|file_name|filename|subject|title)$/i)
    const personEntry = findValue(/^(attendee|receiver|recipient|person|name|sender|author|owner)$/i)
    const fileEntry = findValue(/^(file_name|filename|file)$/i)
    const subjectEntry = findValue(/^(subject|title)$/i)
    const sourceEntry = findValue(/^(source|from)$/i)
    const targetEntry = findValue(/^(target|to)$/i)
    let from: string | undefined
    let to: string | undefined

    if (docEntry && personEntry && docEntry !== personEntry) {
      const fileName = fileEntry ? readable(fileEntry[1]) : readable(docEntry[1])
      const subject = subjectEntry ? readable(subjectEntry[1]) : undefined
      const person = readable(personEntry[1])
      if (fileName && person) {
        const documentId = addNode('Document', subject || fileName, fileName)
        const personId = addNode('Person', person)
        from = personId
        to = documentId
      }
    } else if (rootName && docEntry) {
      const fileName = fileEntry ? readable(fileEntry[1]) : readable(docEntry[1])
      const subject = subjectEntry ? readable(subjectEntry[1]) : undefined
      if (fileName) {
        from = addNode('Person', rootName)
        to = addNode('Document', subject || fileName, fileName)
      }
    } else if (rootName && personEntry) {
      const person = readable(personEntry[1])
      if (person && person !== rootName) {
        from = addNode('Person', rootName)
        to = addNode('Person', person)
      }
    } else if (sourceEntry && targetEntry) {
      const source = readable(sourceEntry[1])
      const target = readable(targetEntry[1])
      if (source && target) {
        from = addNode(humanize(sourceEntry[0]), source)
        to = addNode(humanize(targetEntry[0]), target)
      }
    }

    if (!from && !to) {
      const scalarEntry = findValue(/^(name|person|department|team|document|file_name|filename|subject|title)$/i)
      const scalarValue = scalarEntry ? readable(scalarEntry[1]) : undefined
      const identityEntry = findValue(/^(id|element_id|file_name|filename|email)$/i)
      const identity = identityEntry ? readable(identityEntry[1]) : undefined
      const properties = Object.fromEntries(
        entries.filter(([key]) => !['embedding', 'raw_text'].includes(key.toLowerCase())),
      )
      if (scalarEntry && scalarValue) {
        addNode(inferredLabel(scalarEntry[0], query), scalarValue, identity || scalarValue, properties)
      }
    }

    if (from && to) {
      const id = `inferred:${rowIndex}:${from}:${to}:${relation}`
      relationships.set(id, { id, from, to, type: relation, caption: relation, properties: {}, inferred: true })
    }
  })
}

function humanize(value: string) {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function inferredLabel(key: string, query: string) {
  if (/person|attendee|receiver|recipient|sender|author|owner/i.test(key)) return 'Person'
  if (/department/i.test(key)) return 'Department'
  if (/team/i.test(key)) return 'Team'
  if (/document|file|subject|title/i.test(key)) return 'Document'
  const queryLabel = query.match(/\(\s*[A-Za-z_]\w*\s*:\s*(Person|Department|Team|Document)\b/i)?.[1]
  if (queryLabel) return humanize(queryLabel)
  return 'Entity'
}

function createGraph(data: unknown, query = ''): { nodes: GraphNode[]; relationships: GraphRelationship[] } {
  const nodes = new Map<string, GraphNode>()
  const relationships = new Map<string, GraphRelationship>()

  const visit = (value: unknown, depth = 0) => {
    if (depth > 20 || value == null) return
    if (Array.isArray(value)) {
      value.forEach((item) => visit(item, depth + 1))
      return
    }
    if (!isRecord(value)) return

    const labels = Array.isArray(value.labels) ? value.labels.filter((label): label is string => typeof label === 'string') : []
    const properties = isRecord(value.properties) ? value.properties : {}
    const rawId = value.id ?? value.elementId

    if (rawId != null && Array.isArray(value.labels)) {
      const id = String(rawId)
      const label = labels[0] || 'Node'
      const caption = readable(properties.name)
        || readable(properties.title)
        || readable(properties.subject)
        || readable(properties.file_name)
        || label
      nodes.set(id, { id, caption, color: colorFor(label), size: 24, labels, properties })
      return
    }

    const from = readable(value.start_node_id ?? value.from)
    const to = readable(value.end_node_id ?? value.to)
    const relationshipType = readable(value.type)
    if (rawId != null && from && to && relationshipType) {
      const id = String(rawId)
      for (const endpoint of [from, to]) {
        if (!nodes.has(endpoint)) {
          nodes.set(endpoint, {
            id: endpoint,
            caption: endpoint.slice(0, 12),
            color: '#91a59a',
            size: 20,
            labels: [],
            properties: {},
            inferred: true,
          })
        }
      }
      relationships.set(id, {
        id,
        from,
        to,
        type: relationshipType,
        caption: relationshipType,
        properties: isRecord(value.properties) ? value.properties : {},
      })
      return
    }

    Object.values(value).forEach((item) => visit(item, depth + 1))
  }

  visit(data)
  if (!nodes.size && Array.isArray(data)) {
    addInferredRowGraph(data, query, nodes, relationships)
  }
  return { nodes: [...nodes.values()], relationships: [...relationships.values()] }
}

function displayValue(value: unknown) {
  if (typeof value === 'string') return value
  if (value === undefined) return '—'
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}

function GraphProperties({ properties }: { properties: JsonRecord }) {
  const entries = Object.entries(properties)
    .filter(([key]) => !['embedding', 'raw_text'].includes(key.toLowerCase()))

  if (!entries.length) return <p className="graph-inspector-empty">No returned properties.</p>

  return (
    <dl className="graph-inspector-properties">
      {entries.map(([key, value]) => (
        <div key={key}>
          <dt>{humanize(key)}</dt>
          <dd><pre>{displayValue(value)}</pre></dd>
        </div>
      ))}
    </dl>
  )
}

function Neo4jGraphInspector({
  selection,
  graph,
  onClose,
  onSelect,
}: {
  selection: GraphSelection
  graph: ReturnType<typeof createGraph>
  onClose: () => void
  onSelect: (selection: GraphSelection) => void
}) {
  if (selection.kind === 'relationship') {
    const relationship = graph.relationships.find((item) => item.id === selection.id)
    if (!relationship) return null
    const from = graph.nodes.find((node) => node.id === relationship.from)
    const to = graph.nodes.find((node) => node.id === relationship.to)

    return (
      <aside className="graph-inspector" aria-label="Selected relationship details">
        <div className="graph-inspector-header">
          <div><span className="graph-inspector-kind">RELATIONSHIP</span><strong>{relationship.type}</strong></div>
          <button type="button" className="graph-inspector-close" onClick={onClose} aria-label="Close inspector">×</button>
        </div>
        <div className="graph-direction">
          <button type="button" onClick={() => onSelect({ kind: 'node', id: relationship.from })}>{from?.caption || relationship.from}</button>
          <span aria-hidden="true">→</span>
          <button type="button" onClick={() => onSelect({ kind: 'node', id: relationship.to })}>{to?.caption || relationship.to}</button>
        </div>
        <div className="graph-inspector-section">
          <h4>Relationship properties</h4>
          <GraphProperties properties={relationship.properties} />
        </div>
        <p className="graph-element-id">Element ID · {relationship.id}</p>
      </aside>
    )
  }

  const node = graph.nodes.find((item) => item.id === selection.id)
  if (!node) return null
  const connected = graph.relationships.filter((relationship) => relationship.from === node.id || relationship.to === node.id)

  return (
    <aside className="graph-inspector" aria-label="Selected node details">
      <div className="graph-inspector-header">
        <div><span className="graph-inspector-kind">NODE</span><strong>{node.caption}</strong></div>
        <button type="button" className="graph-inspector-close" onClick={onClose} aria-label="Close inspector">×</button>
      </div>
      <div className="graph-labels">
        {(node.labels.length ? node.labels : ['Entity']).map((label) => <span key={label}>{label}</span>)}
        {node.inferred && <span className="graph-inferred-badge">Inferred</span>}
      </div>
      <div className="graph-inspector-section">
        <h4>Properties</h4>
        <GraphProperties properties={node.properties} />
      </div>
      {connected.length > 0 && (
        <div className="graph-inspector-section">
          <h4>Relationships · {connected.length}</h4>
          <ul className="graph-neighbor-list">
            {connected.map((relationship) => {
              const isOutgoing = relationship.from === node.id
              const neighborId = isOutgoing ? relationship.to : relationship.from
              const neighbor = graph.nodes.find((item) => item.id === neighborId)
              return (
                <li key={relationship.id}>
                  <span>{isOutgoing ? '→' : '←'} {relationship.type}</span>
                  <button type="button" onClick={() => onSelect({ kind: 'node', id: neighborId })}>
                    {neighbor?.caption || neighborId}
                  </button>
                </li>
              )
            })}
          </ul>
        </div>
      )}
      <p className="graph-element-id">Element ID · {node.id}</p>
    </aside>
  )
}

export function Neo4jGraphView({ data, query = '' }: { data: unknown; query?: string }) {
  const graph = useMemo(() => createGraph(data, query), [data, query])
  const [graphError, setGraphError] = useState('')
  const [selection, setSelection] = useState<GraphSelection | null>(null)
  const nvlRef = useRef<NVL | null>(null)
  const nvlOptions = useMemo(() => ({
    layout: 'forceDirected' as const,
    renderer: 'canvas' as const,
    disableTelemetry: true,
  }), [])
  const interactionOptions = useMemo(() => ({
    selectOnClick: true,
    drawShadowOnHover: true,
    selectOnRelease: false,
    excludeNodeMargin: true,
  }), [])
  const mouseEventCallbacks = useMemo<MouseEventCallbacks>(() => ({
    onZoomAndPan: true,
    onPan: true,
    onDrag: true,
    onNodeClick: (node) => setSelection({ kind: 'node', id: node.id }),
    onRelationshipClick: (relationship) => setSelection({ kind: 'relationship', id: relationship.id }),
    onCanvasClick: () => setSelection(null),
  }), [])

  if (!graph.nodes.length) {
    return <p className="graph-empty">No graph entities could be inferred from these results. Return nodes, relationships, or entity columns such as document and person names to visualize them.</p>
  }

  return (
    <div className="graph-view">
      <div className="graph-toolbar">
        <div className="graph-counts">
          <span>{graph.nodes.length} nodes</span>
          <span className="graph-toolbar-separator">·</span>
          <span>{graph.relationships.length} relationships</span>
        </div>
        <span className="graph-hint">
          {graph.relationships.length ? 'Click a node or edge to inspect · drag to move · scroll to zoom' : 'Entity rows only · no relationships returned'}
        </span>
        <div className="graph-controls" aria-label="Graph controls">
          <button type="button" onClick={() => nvlRef.current?.fit(graph.nodes.map((node) => node.id))}>Fit</button>
          <button type="button" onClick={() => nvlRef.current?.resetZoom()}>Reset zoom</button>
        </div>
      </div>
      {graphError ? (
        <p className="graph-empty">Graph renderer couldn’t initialize: {graphError}</p>
      ) : (
        <div className={`graph-browser${selection ? ' graph-browser-inspecting' : ''}`}>
          <div className="graph-canvas" aria-label="Neo4j query result graph">
            <InteractiveNvlWrapper
              ref={nvlRef}
              nodes={graph.nodes}
              rels={graph.relationships}
              nvlOptions={nvlOptions}
              interactionOptions={interactionOptions}
              mouseEventCallbacks={mouseEventCallbacks}
              onInitializationError={(error) => setGraphError(error instanceof Error ? error.message : 'Unknown rendering error')}
            />
          </div>
          {selection && (
            <Neo4jGraphInspector
              selection={selection}
              graph={graph}
              onClose={() => setSelection(null)}
              onSelect={setSelection}
            />
          )}
        </div>
      )}
    </div>
  )
}