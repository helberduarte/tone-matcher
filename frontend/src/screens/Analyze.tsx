import { useState, type FormEvent } from 'react'
import { ApiError, postMatch } from '../api/client'
import { ResultPanel } from '../components/ResultPanel'
import type { Instrument, MatchResponse } from '../types'

type AnalyzeStatus = 'idle' | 'loading' | 'success' | 'error'

const FIELD_CLASS =
  'mt-1 w-full rounded-md border border-border-subtle bg-surface-raised px-3 py-2 text-slate-100'
const LABEL_CLASS = 'block text-sm text-slate-300'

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
      <h1 className="text-2xl font-bold text-slate-100">Analisar áudio</h1>
      <p className="mt-1 text-slate-400">
        Gera um patch novo a partir de um link do YouTube, um arquivo local, ou um stem já
        isolado em <code className="rounded bg-surface-raised px-1 py-0.5">inputs/stems_manuais/</code>.
      </p>

      <form onSubmit={(event) => void handleSubmit(event)} className="mt-6 max-w-lg space-y-4">
        <div>
          <label htmlFor="instrument" className={LABEL_CLASS}>
            Instrumento
          </label>
          <select
            id="instrument"
            value={instrument}
            onChange={(event) => setInstrument(event.target.value as Instrument)}
            className={FIELD_CLASS}
          >
            <option value="guitar">Guitarra</option>
            <option value="bass">Baixo</option>
            <option value="keyboard">Teclado</option>
          </select>
        </div>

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
          className="rounded-md bg-slate-100 px-4 py-2 text-sm font-semibold text-surface disabled:opacity-50"
        >
          {status === 'loading' ? 'Analisando…' : 'Analisar'}
        </button>
      </form>

      {status === 'loading' && (
        <p className="mt-6 text-sm text-slate-400">
          Rodando o pipeline — isso pode levar alguns minutos.
        </p>
      )}

      {status === 'error' && (
        <p className="mt-6 rounded-md bg-red-950/40 px-3 py-2 text-sm text-red-300" role="alert">
          {errorMessage}
        </p>
      )}

      {status === 'success' && response !== null && (
        <div className="mt-6">
          {response.warning && (
            <p
              className="mb-3 rounded-md bg-amber-950/40 px-3 py-2 text-sm text-amber-300"
              role="alert"
            >
              ⚠ {response.warning}
            </p>
          )}
          <ResultPanel instrument={instrument} patch={response.result} />
        </div>
      )}
    </section>
  )
}
