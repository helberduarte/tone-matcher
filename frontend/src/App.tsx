import { useState } from 'react'
import { AnalyzeScreen } from './screens/Analyze'
import { LibraryScreen } from './screens/Library'

type Tab = 'library' | 'analyze'

const TABS: { id: Tab; label: string }[] = [
  { id: 'library', label: 'Biblioteca' },
  { id: 'analyze', label: 'Analisar' },
]

function App() {
  const [tab, setTab] = useState<Tab>('library')

  return (
    <div className="min-h-screen text-slate-100">
      <header className="border-b border-border-subtle/80 px-6 py-4 backdrop-blur-sm">
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-guitar" aria-hidden="true" />
          <h1 className="text-xl font-semibold tracking-tight">
            Tone Matcher{' '}
            <span className="font-mono text-sm font-normal tracking-widest text-slate-500 uppercase">
              workstation
            </span>
          </h1>
        </div>
        <nav
          className="mt-4 flex gap-1 rounded-full border border-border-subtle bg-surface-raised/60 p-1"
          aria-label="Navegação principal"
        >
          {TABS.map(({ id, label }) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              aria-current={tab === id ? 'page' : undefined}
              className={`rounded-full px-4 py-1.5 font-mono text-xs tracking-wider uppercase transition-colors ${
                tab === id ? 'bg-guitar/15 text-guitar' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {label}
            </button>
          ))}
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-8">
        {tab === 'library' ? <LibraryScreen /> : <AnalyzeScreen />}
      </main>
    </div>
  )
}

export default App
