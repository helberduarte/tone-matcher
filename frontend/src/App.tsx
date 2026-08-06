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
    <div className="min-h-screen bg-surface text-slate-100">
      <header className="border-b border-border-subtle px-6 py-4">
        <h1 className="text-xl font-semibold tracking-tight">
          Tone Matcher <span className="font-normal text-slate-500">workstation</span>
        </h1>
        <nav className="mt-4 flex gap-1" aria-label="Navegação principal">
          {TABS.map(({ id, label }) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              aria-current={tab === id ? 'page' : undefined}
              className={`rounded-md px-3 py-1.5 text-sm font-medium ${
                tab === id
                  ? 'bg-surface-raised text-slate-100'
                  : 'text-slate-400 hover:text-slate-200'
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
