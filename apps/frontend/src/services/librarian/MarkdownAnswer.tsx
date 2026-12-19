import { useEffect, useId, useState, Children, isValidElement, type ReactNode } from 'react'
import ReactMarkdown, { type Components } from 'react-markdown'
import rehypeHighlight from 'rehype-highlight'
import remarkGfm from 'remark-gfm'
import 'highlight.js/styles/github.css'

type CodeElementProps = {
  className?: string
  children?: ReactNode
}

function MermaidDiagram({ chart }: { chart: string }) {
  const [renderState, setRenderState] = useState<{ chart: string; svg?: string; error?: boolean } | null>(null)
  const id = useId().replaceAll(':', '')

  useEffect(() => {
    let cancelled = false

    void import('mermaid').then(({ default: mermaid }) => {
      mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'neutral' })
      return mermaid.render(`basidex-diagram-${id}`, chart)
    }).then(({ svg: renderedSvg }) => {
      if (!cancelled) setRenderState({ chart, svg: renderedSvg })
    }).catch(() => {
      if (!cancelled) setRenderState({ chart, error: true })
    })

    return () => { cancelled = true }
  }, [chart, id])

  const currentRender = renderState?.chart === chart ? renderState : null
  if (currentRender?.error) {
    return <pre className="mermaid-fallback"><code>{chart}</code></pre>
  }
  if (!currentRender?.svg) return <div className="mermaid-pending" role="status">Rendering diagram…</div>

  return <div className="mermaid-diagram" role="img" aria-label="Mermaid diagram" dangerouslySetInnerHTML={{ __html: currentRender.svg }} />
}

const markdownComponents: Components = {
  pre({ children, ...props }) {
    const code = Children.toArray(children)[0]
    if (isValidElement<CodeElementProps>(code) && code.props.className?.split(/\s+/).includes('language-mermaid')) {
      return <MermaidDiagram chart={String(code.props.children ?? '').replace(/\n$/, '')} />
    }
    return <pre {...props}>{children}</pre>
  },
}

export function MarkdownAnswer({ content }: { content: string }) {
  return (
    <div className="answer-markdown">
      <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]} components={markdownComponents}>
        {content}
      </ReactMarkdown>
    </div>
  )
}