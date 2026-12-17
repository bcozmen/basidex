# Basidex

**Basidex turns a company's changing document archive into a connected knowledge base that can answer questions with evidence.** Its purpose is to make cross-document facts, relationships, and history easier to retrieve without repeating expensive document analysis for every question.

Basidex is designed around an offline/online split: parse and enrich documents during initial setup and as new files arrive, then keep day-to-day RAG queries comparatively lightweight. Answers should include source evidence and respect the caller's permissions.

> **Status:** early development. RAG libraries and examples exist, but ingestion, graph enrichment, per-user authorization, and the user-facing app are not implemented. This is not yet a production document platform.

## How it works

```mermaid
flowchart LR
    D[Documents and updates] --> C[Clerk · ingestion]
    C --> G[(Neo4j knowledge graph)]
    G --> A[Archivist · enrichment]
    A --> G
    G --> L[Librarian · RAG]
    L --> R[Evidence-backed answers]
```

- **Clerk** will parse uploads, preserve metadata and permissions, and add new documents over time.
- **Archivist** will do the compute-heavy extraction and graph enrichment, initially in bulk and later incrementally.
- **Librarian** will retrieve relevant graph evidence and answer questions. A chat UI and graph exploration are planned.

## Design goals

The target is good answers at low operating cost, anchored to one **RTX 4090 with 24 GB VRAM**. The hard constraint is that each workload stage fits in that budget; ingestion and serving models can be loaded and unloaded between their different lifecycles. A stretch goal is to keep the LLM, embedder, and reranker resident together.

Current model candidates are Qwen4-35B-A3B, Qwen3-Embedding-4B, and Qwen3-Reranker-4B. For document understanding, the candidates are Docling with OCR/layout/table/vision components, or PaddleOCR-VL-1.6 with Qwen3-VL-4B. These configurations and their memory/performance trade-offs still need measurement.

## Authorization

User authentication is expected outside Neo4j. The API must enforce permissions during vector, full-text, hybrid, and Cypher retrieval. ABAC, groups, and individual grants are under consideration. **Authorization is not implemented:** current examples use one database identity and are for private test data only; read-only credentials are not per-user access control.

## Quick start

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```sh
uv python install 3.12
uv sync --all-packages --group examples --locked
uv run --package tools python packages/tools/examples/example.py
uv run pytest
```

The tools example runs offline. For the live RAG demo, configure model endpoints and Neo4j as described in the [RAG example guide](examples/rag_agent/README.md). App commands are still scaffolds.

## Evaluation

- **Development:** [CorporateBench](https://arxiv.org/abs/2608.27391), using the [Streamvibe](https://huggingface.co/datasets/epiq-ai-labs/epiq-laer-corporate-benchmark) corpus (3,925 documents).
- **Product scale:** [EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench) contains 500K+ synthetic enterprise documents and 500 questions; its [leaderboard](https://huggingface.co/spaces/onyx-dot-app/EnterpriseRAG-Bench-Leaderboard) provides a public comparison point.

Our initial Librarian baseline uses a non-LLM-parsed, unenriched graph; it is not directly comparable with the public leaderboard. For reference, the [Fireworks CorporateBench leaderboard](https://fireworks.ai/specialized-intelligence-index/benchmarks/legal/epiq-laer-corporatebench) reports:

| System | Score | Cost/task | Duration/task |
| --- | ---: | ---: | ---: |
| GPT-6.1 Sol — highest listed | 82.2% ± 2.2 (avg@3) | $0.41 | 7m 17s |
| GPT-6 Astra | 82.0% ± 1.8 (avg@3) | $2.42 | 8m 53s |
| Hy4 Flash — lowest listed cost and fastest | 75.9% ± 0.7 (avg@3) | $0.01 | 3m 17s |
| GPT-6 Luna | 71.7% ± 3.5 (avg@3) | $0.04 | 7m 57s |
| **Basidex with Qwen4 35B A3B** | **~65% accuracy** | **~$0.001** | **25s/task** |

## Workspace

The uv workspace includes three apps and four packages. The root project is non-packaged: it owns workspace configuration and shared development dependencies, while the `examples` dependency group provides the libraries needed by runnable root-level examples. Applications and libraries declare their own runtime dependencies; for example, `models` depends on `qcypher`, while the root itself has no runtime dependencies.

| Type | Project | Purpose / status |
| --- | --- | --- |
| App | [Clerk](apps/clerk/README.md) | Document ingestion · planned |
| App | [Archivist](apps/archivist/README.md) | Offline graph enrichment · planned |
| App | [Librarian](apps/librarian/README.md) | User-facing RAG · app planned, agent example available |
| Package | [Docuflow](packages/docuflow/README.md) | Document parsing · prototype |
| Package | [Models](packages/models/README.md) | LLMs, embeddings, agents · available |
| Package | [Tools](packages/tools/README.md) | Search and retrieval · available |
| Package | [qcypher](packages/qcypher/README.md) | Cypher and prompt backends · available |

## Development

```sh
uv run pytest
uv build --all-packages
```

CI tests Python 3.12–3.14 on Linux. See [CI configuration](.github/workflows/ci.yml) and the project READMEs above for package-specific usage.
