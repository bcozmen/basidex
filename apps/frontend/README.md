# Basidex frontend

React/Vite host application for Basidex services. The app entry point mounts the reusable Librarian chat service; other services can be mounted in the same host as the product grows.

## Run locally

From this directory, install the npm dependencies and start Vite:

```sh
npm install
npm run dev
```

Start the Librarian API separately as described in [the Librarian README](../librarian/README.md). Vite proxies `/api/ask` to `http://127.0.0.1:8008/ask` by default, so the browser does not need a direct cross-origin connection.

Optional root `.env` settings:

- `VITE_LIBRARIAN_API_URL` — browser-visible API base path; defaults to `/api`.
- `VITE_LIBRARIAN_PROXY_TARGET` — development proxy target; defaults to `http://127.0.0.1:8008`.
- `VITE_PORT` — Vite development server port; defaults to `3000`.

## Reuse the chat service

The embeddable component is exported from `src/services/librarian/LibrarianChat.tsx`:

```tsx
import { LibrarianChat } from './services/librarian/LibrarianChat'

<LibrarianChat title="Research assistant" apiUrl="/api" />
```

`apiUrl` is the base URL for the Librarian API, with `/ask` appended. The component owns its conversation state and consumes the API's Server-Sent Events stream. Reasoning and tool activity are initially collapsed; tool results have their own collapsed disclosures, while generated answers remain visible.

Answers render GitHub-Flavored Markdown, highlighted code, and fenced Mermaid diagrams. Search calls and their results are grouped into nested disclosures. Query Search results can also open the independent `Neo4jGraphView` service exported from `src/services/graph/index.ts`; it accepts normalized node/path rows and renders them with NVL.

Build/type-check with `npm run build`; run the configured linter with `npm run lint`.