import { isKeyboardPatch, type Instrument, type PatchResponse } from '../types'
import { formatConfidence } from '../utils/format'
import { Row, WarningBanner } from './primitives'

export type CardStatus = 'loading' | 'empty' | 'error' | 'ready'

interface InstrumentCardProps {
  instrument: Instrument
  label: string
  status: CardStatus
  patch: PatchResponse | null
  errorMessage?: string
}

const ACCENT_BORDER_CLASS: Record<Instrument, string> = {
  guitar: 'border-guitar/40 shadow-[0_0_40px_-22px_var(--color-guitar)]',
  bass: 'border-bass/40 shadow-[0_0_40px_-22px_var(--color-bass)]',
  keyboard: 'border-keyboard/40 shadow-[0_0_40px_-22px_var(--color-keyboard)]',
}

const ACCENT_DOT_CLASS: Record<Instrument, string> = {
  guitar: 'bg-guitar',
  bass: 'bg-bass',
  keyboard: 'bg-keyboard',
}

const STATUS_LABEL: Record<CardStatus, string> = {
  loading: 'SCANNING',
  empty: 'STANDBY',
  error: 'FAULT',
  ready: 'READY',
}

const STATUS_CLASS: Record<CardStatus, string> = {
  loading: 'text-slate-400',
  empty: 'text-slate-600',
  error: 'text-red-400',
  ready: 'text-emerald-400',
}

export function InstrumentCard({ instrument, label, status, patch, errorMessage }: InstrumentCardProps) {
  return (
    <div
      className={`rounded-2xl border bg-surface-raised/80 p-5 backdrop-blur-sm ${ACCENT_BORDER_CLASS[instrument]}`}
      data-testid={`instrument-card-${instrument}`}
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className={`h-1.5 w-1.5 rounded-full ${ACCENT_DOT_CLASS[instrument]}`} aria-hidden="true" />
          <h2 className="text-base font-semibold text-slate-100">{label}</h2>
        </div>
        <span className={`font-mono text-[10px] tracking-widest ${STATUS_CLASS[status]}`}>
          {STATUS_LABEL[status]}
        </span>
      </div>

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
              {patch.match.warning && <WarningBanner text={patch.match.warning} />}
            </>
          ) : (
            <>
              <Row label="Dispositivo" value={patch.device} />
              <Row label="Blocos ativos" value={String(patch.blocks.filter((block) => block.enabled).length)} />
              <Row label="Confiança" value={formatConfidence(patch.confidence_score)} />
              {patch.warning && <WarningBanner text={patch.warning} />}
            </>
          )}
        </dl>
      )}
    </div>
  )
}
