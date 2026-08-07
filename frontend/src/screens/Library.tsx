import { useEffect, useState } from 'react'
import { ApiError, fetchPatch } from '../api/client'
import { InstrumentCard, type CardStatus } from '../components/InstrumentCard'
import type { Instrument, PatchResponse } from '../types'

interface PatchState {
  status: CardStatus
  patch: PatchResponse | null
  errorMessage?: string
}

interface InstrumentDescriptor {
  id: Instrument
  label: string
}

const INSTRUMENTS: InstrumentDescriptor[] = [
  { id: 'guitar', label: 'Guitarra — NUX MG-30' },
  { id: 'bass', label: 'Baixo — M-VAVE Tank-B' },
  { id: 'keyboard', label: 'Teclado — SoundFonts' },
]

function initialState(): Record<Instrument, PatchState> {
  return {
    guitar: { status: 'loading', patch: null },
    bass: { status: 'loading', patch: null },
    keyboard: { status: 'loading', patch: null },
  }
}

export function LibraryScreen() {
  const [patchStates, setPatchStates] = useState<Record<Instrument, PatchState>>(initialState)

  useEffect(() => {
    let cancelled = false

    for (const { id } of INSTRUMENTS) {
      fetchPatch(id)
        .then((patch) => {
          if (cancelled) return
          setPatchStates((prev) => ({
            ...prev,
            [id]: { status: patch !== null ? 'ready' : 'empty', patch },
          }))
        })
        .catch((error: unknown) => {
          if (cancelled) return
          const message = error instanceof ApiError ? error.message : 'Erro inesperado ao buscar o patch.'
          setPatchStates((prev) => ({
            ...prev,
            [id]: { status: 'error', patch: null, errorMessage: message },
          }))
        })
    }

    return () => {
      cancelled = true
    }
  }, [])

  return (
    <section>
      <p className="font-mono text-xs tracking-widest text-slate-600 uppercase">LIBRARY.INDEX</p>
      <h1 className="mt-1 text-2xl font-bold text-slate-100">Biblioteca de patches</h1>
      <p className="mt-1 text-slate-400">Resultado mais recente gerado por instrumento.</p>

      <div className="mt-6 grid gap-4 sm:grid-cols-3">
        {INSTRUMENTS.map(({ id, label }) => (
          <InstrumentCard
            key={id}
            instrument={id}
            label={label}
            status={patchStates[id].status}
            patch={patchStates[id].patch}
            errorMessage={patchStates[id].errorMessage}
          />
        ))}
      </div>
    </section>
  )
}
