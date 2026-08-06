import { isKeyboardPatch, type Instrument, type PatchResponse } from '../types'

export type CardStatus = 'loading' | 'empty' | 'error' | 'ready'

interface InstrumentCardProps {
  instrument: Instrument
  label: string
  status: CardStatus
  patch: PatchResponse | null
  errorMessage?: string
}

const ACCENT_CLASS: Record<Instrument, string> = {
  guitar: 'border-guitar text-guitar',
  bass: 'border-bass text-bass',
  keyboard: 'border-keyboard text-keyboard',
}

function formatConfidence(score: number): string {
  return `${Math.round(score * 100)}%`
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-baseline justify-between gap-4">
      <dt className="text-sm text-slate-400">{label}</dt>
      <dd className="text-sm font-medium text-slate-100">{value}</dd>
    </div>
  )
}

function Warning({ text }: { text: string }) {
  return (
    <p className="mt-3 rounded-md bg-amber-950/40 px-2 py-1.5 text-xs text-amber-300" role="alert">
      ⚠ {text}
    </p>
  )
}

export function InstrumentCard({ instrument, label, status, patch, errorMessage }: InstrumentCardProps) {
  return (
    <div
      className={`rounded-xl border bg-surface-raised p-5 ${ACCENT_CLASS[instrument]}`}
      data-testid={`instrument-card-${instrument}`}
    >
      <h2 className="text-base font-semibold">{label}</h2>

      {status === 'loading' && <p className="mt-3 text-sm text-slate-400">Carregando…</p>}

      {status === 'error' && (
        <p className="mt-3 text-sm text-red-400" role="alert">
          {errorMessage ?? 'Erro ao carregar.'}
        </p>
      )}

      {status === 'empty' && (
        <p className="mt-3 text-sm text-slate-400">
          Nenhum patch gerado ainda. Rode{' '}
          <code className="rounded bg-surface px-1 py-0.5 text-slate-300">
            tone-matcher --instrument {instrument}
          </code>
          .
        </p>
      )}

      {status === 'ready' && patch !== null && (
        <dl className="mt-3 space-y-1.5">
          {isKeyboardPatch(patch) ? (
            <>
              <Row label="Preset" value={patch.match.preset_name} />
              <Row label="Confiança" value={formatConfidence(patch.match.confidence_score)} />
              {patch.match.warning && <Warning text={patch.match.warning} />}
            </>
          ) : (
            <>
              <Row label="Dispositivo" value={patch.device} />
              <Row label="Blocos ativos" value={String(patch.blocks.filter((block) => block.enabled).length)} />
              <Row label="Confiança" value={formatConfidence(patch.confidence_score)} />
              {patch.warning && <Warning text={patch.warning} />}
            </>
          )}
        </dl>
      )}
    </div>
  )
}
