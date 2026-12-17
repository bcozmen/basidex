# Basidex

**An agentic, knowledge-graph RAG system for evolving business documents.** Basidex aims to ingest documents, enrich a Neo4j knowledge graph, and answer questions with evidence from authorized sources.

> **Status:** early development. Core RAG libraries and examples are available; document ingestion, graph enrichment, the user-facing app, and per-user authorization are not implemented. This is not yet a production document platform.

## Architecture

```mermaid
flowchart LR
    D[Documents] --> C[Clerk · ingestion]
    C --> G[(Neo4j knowledge graph)]
    G --> A[Archivist · enrichment]
    A --> G
    G --> L[Librarian · RAG]
    L --> R[Answers with evidence]
```

- **Clerk** will parse and normalize uploads, preserve metadata and permissions, and add documents over time.
- **Archivist** will extract facts and enrich the graph without widening access to restricted sources.
- **Librarian** will retrieve authorized evidence and answer questions. Chat UI and graph exploration are planned.

## Goals and hardware target

Basidex aims to deliver strong answers at low operating cost. The expensive document parsing and knowledge-graph enrichment should happen in Archivist during initial setup and incrementally as new documents arrive; routine Librarian queries should stay comparatively lightweight.

The hardware anchor is a single **RTX 4090 (24 GB VRAM)**. The hard goal is to run every workload stage within 24 GB peak VRAM by loading and unloading models across their separate lifecycles. A softer goal is to keep the online LLM, embedding model, and reranker resident together in that budget. Quality and latency must remain acceptable.

Candidate model stack:

| Role | Candidate |
| --- | --- |
| Agent LLM | Qwen4-35B-A3B |
| Embeddings | Qwen3-Embedding-4B |
| Reranking | Qwen3-Reranker-4B |
| Document understanding | Docling with RapidOCR, Layout Heron, Granite Vision 4.1, and TableFormer; alternatively PaddleOCR-VL-1.6 with Qwen3-VL-4B |


## Authorization

Authentication is expected to live in the API or an external identity provider; user nodes in Neo4j are not required. The server must enforce policy during retrieval across vector, full-text, hybrid, and Cypher queries. The eventual model may combine ABAC, groups, and individual grants. **Authorization is not implemented:** current examples use a single database identity and are for private test data only. Read-only credentials do not provide per-user access control.

## Quick start

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```sh
uv python install 3.12
uv sync --all-packages --locked
uv run --package tools python packages/tools/examples/example.py
uv run pytest
```

The tools example runs offline. To try the live RAG demo, configure model endpoints and Neo4j first; see the [RAG example guide](examples/rag_agent/README.md). The app commands are still greeting-only scaffolds.

## Evaluation

- **Development:** [CorporateBench](https://arxiv.org/abs/2608.27391), using its [Streamvibe](https://huggingface.co/datasets/epiq-ai-labs/epiq-laer-corporate-benchmark) company corpus (3,925 documents) as the approximately 4K-document development target. The benchmark also includes larger companies and reports separate knowledge-base and RAG results across tasks and scales.
- **Product scale:** [EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench) contains 500K+ synthetic enterprise documents and 500 questions; its [leaderboard](https://huggingface.co/spaces/onyx-dot-app/EnterpriseRAG-Bench-Leaderboard) provides a public comparison point.

For context, the [Fireworks CorporateBench leaderboard](https://fireworks.ai/specialized-intelligence-index/benchmarks/legal/epiq-laer-corporatebench), updated Dec 16, 2026, reports examples from its hosted evaluation:

| System | Score | Cost/task | Duration/task |
| --- | ---: | ---: | ---: |
| GPT-6.1 Sol — highest listed | 82.2% ± 2.2 (avg@3) | $0.41 | 7m 17s |
| GPT-6 Astra | 82.0% ± 1.8 (avg@3) | $2.42 | 8m 53s |
| Hy4 Flash — lowest listed cost and fastest | 75.9% ± 0.7 (avg@3) | $0.01 | 3m 17s |
| GPT-6 Luna | 71.7% ± 3.5 (avg@3) | $0.04 | 7m 57s |
| **Basidex — initial internal run** | **~65% accuracy** | **<$0.01 estimated; not measured** | **25s/task** |

Leaderboard scores use the official 128-task protocol averaged over three runs. Basidex's preliminary result used Librarian with a non-LLM-parsed, unenriched graph and is not directly comparable to those scores; its cost estimate is unmeasured.

## Projects

| Project | Purpose | Status |
| --- | --- | --- |
| [Clerk](apps/clerk/README.md) | Document ingestion | Planned |
| [Archivist](apps/archivist/README.md) | Offline graph enrichment | Planned |
| [Librarian](apps/librarian/README.md) | User-facing RAG | Libraries/examples available; app planned |
| [Docuflow](packages/docuflow/README.md) | Document parsing | Prototype |
| [Models](packages/models/README.md) | LLMs, embeddings, agents | Implemented library |
| [Tools](packages/tools/README.md) | Search and retrieval | Implemented library |
| [qcypher](packages/qcypher/README.md) | Cypher and prompt backends | Implemented library |

## Development

```sh
uv run pytest
uv build --all-packages
```

CI tests Python 3.12–3.14 on Linux. See [CI configuration](.github/workflows/ci.yml) and the project READMEs above for package-specific usage.
