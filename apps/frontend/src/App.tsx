import { LibrarianChat } from './services/librarian/LibrarianChat'
import './App.css'

/** Application entry point: mount RAG services here as the product grows. */
function App() {
  return (
    <main className="app-shell">
      <section className="service-host" aria-label="Librarian service">
        <LibrarianChat />
      </section>
    </main>
  )
}

export default App