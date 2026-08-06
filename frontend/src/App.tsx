import { LibraryScreen } from './screens/Library'

function App() {
  return (
    <div className="min-h-screen bg-surface text-slate-100">
      <header className="border-b border-border-subtle px-6 py-4">
        <h1 className="text-xl font-semibold tracking-tight">
          Tone Matcher <span className="font-normal text-slate-500">workstation</span>
        </h1>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-8">
        <LibraryScreen />
      </main>
    </div>
  )
}

export default App
