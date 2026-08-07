import { useState, type FormEvent } from 'react'
import { ApiError, postMatch } from '../api/client'
import { ResultPanel } from '../components/ResultPanel'
import { WarningBanner } from '../components/primitives'
import type { Instrument, MatchResponse } from '../types'

type AnalyzeStatus = 'idle' | 'loading' | 'success' | 'error'

const FIELD_CLASS =
  'mt-1.5 w-full rounded-lg border border-border-subtle bg-surface-raised/80 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 outline-none focus:border-slate-500'
const LABEL_CLASS = 'block font-mono text-[11px] tracking-wider text-slate-500 uppercase'

const INSTRUMENT_OPTIONS: { id: Instrument; label: string }[] = [
  { id: 'guitar', label: 'Guitarra' },
  { id: 'bass', label: 'Baixo' },
  { id: 'keyboard', label: 'Teclado' },
]

const INSTRUMENT_ACTIVE_CLASS: Record<Instrument, string> = {
  guitar: 'border-guitar/60 bg-guitar/15 text-guitar',
  bass: 'border-bass/60 bg-bass/15 text-bass',
  keyboard: 'border-keyboard/60 bg-keyboard/15 text-keyboard',
}

const SUBMIT_BUTTON_CLASS: Record<Instrument, string> = {
  guitar: 'bg-guitar text-black hover:brightness-110',
  bass: 'bg-bass text-black hover:brightness-110',
  keyboard: 'bg-keyboard text-black hover:brightness-110',
}

export function AnalyzeScreen() {
  const [instrument, setInstrument] = useState<Instrument>('guitar')
  const [youtubeUrl, setYoutubeUrl] = useState('')
  const [inputPath, setInputPath] = useState('')
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [status, setStatus] = useState<AnalyzeStatus>('idle')
  const [response, setResponse] = useState<MatchResponse | null>(null)
  const [errorMessage, setErrorMessage] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setStatus('loading')
    setErrorMessage('')

    try {
      const result = await postMatch({
        instrument,
        youtube_url: youtubeUrl || undefined,
        input_path: inputPath || undefined,
        start: start || undefined,
        end: end || undefined,
      })
      setResponse(result)
      setStatus('success')
    } catch (error: unknown) {
      const message = error instanceof ApiError ? error.message : 'Erro inesperado ao analisar.'
      setErrorMessage(message)
      setStatus('error')
    }
  }

  return (
    <section>
      <p className="font-mono text-xs tracking-widest text-slate-600 uppercase">ANALYZE.RUN</p>
      <h1 className="mt-1 text-2xl font-bold text-slate-100">Analisar áudio</h1>
      <p className="mt-1 text-slate-400">
        Gera um patch novo a partir de um link do YouTube, um arquivo local, ou um stem já
        isolado em <code className="rounded bg-surface-raised px-1 py-0.5">inputs/stems_manuais/</code>.
      </p>

      <form onSubmit={(event) => void handleSubmit(event)} className="mt-6 max-w-lg space-y-4">
        <fieldset>
          <legend className={LABEL_CLASS}>Instrumento</legend>
          <div className="mt-1.5 flex gap-2">
            {INSTRUMENT_OPTIONS.map(({ id, label }) => (
              <button
                key={id}
                type="button"
                aria-pressed={instrument === id}
                onClick={() => setInstrument(id)}
                className={`flex-1 rounded-lg border px-3 py-2 text-sm font-medium transition-colors ${
                  instrument === id
                    ? INSTRUMENT_ACTIVE_CLASS[id]
                    : 'border-border-subtle text-slate-400 hover:text-slate-200'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </fieldset>

        <div>
          <label htmlFor="youtube-url" className={LABEL_CLASS}>
            Link do YouTube (opcional)
          </label>
          <input
            id="youtube-url"
            type="text"
            value={youtubeUrl}
            onChange={(event) => setYoutubeUrl(event.target.value)}
            placeholder="https://youtu.be/..."
            className={FIELD_CLASS}
          />
        </div>

        <div>
          <label htmlFor="input-path" className={LABEL_CLASS}>
            Ou caminho de um arquivo local (opcional)
          </label>
          <input
            id="input-path"
            type="text"
            value={inputPath}
            onChange={(event) => setInputPath(event.target.value)}
            placeholder="inputs/minha_faixa.wav"
            className={FIELD_CLASS}
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label htmlFor="start" className={LABEL_CLASS}>
              Início (MM:SS)
            </label>
            <input
              id="start"
              type="text"
              value={start}
              onChange={(event) => setStart(event.target.value)}
              placeholder="01:15"
              className={FIELD_CLASS}
            />
          </div>
          <div>
            <label htmlFor="end" className={LABEL_CLASS}>
              Fim (MM:SS)
            </label>
            <input
              id="end"
              type="text"
              value={end}
              onChange={(event) => setEnd(event.target.value)}
              placeholder="02:33"
              className={FIELD_CLASS}
            />
          </div>
        </div>
        <p className="text-xs text-slate-500">
          Se nenhum link/arquivo for informado, a API usa um stem já isolado em
          inputs/stems_manuais/ (via MANUAL), se houver.
        </p>

        <button
          type="submit"
          disabled={status === 'loading'}
          className={`rounded-full px-5 py-2 font-mono text-xs font-semibold tracking-wider uppercase transition disabled:opacity-40 ${SUBMIT_BUTTON_CLASS[instrument]}`}
        >
          {status === 'loading' ? 'Analisando…' : 'Analisar'}
        </button>
      </form>

      {status === 'loading' && (
        <p className="mt-6 font-mono text-xs tracking-wider text-slate-500 uppercase">
          Rodando o pipeline — isso pode levar alguns minutos.
        </p>
      )}

      {status === 'error' && (
        <p
          className="mt-6 flex items-start gap-2 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-300"
          role="alert"
        >
          <span aria-hidden="true">⚠</span>
          <span>{errorMessage}</span>
        </p>
      )}

      {status === 'success' && response !== null && (
        <div className="mt-6">
          {response.warning && <WarningBanner text={response.warning} />}
          <div className="mt-3">
            <ResultPanel instrument={instrument} patch={response.result} />
          </div>
        </div>
      )}
    </section>
  )
}
