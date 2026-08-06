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

const ACCENT_CLASS: Record<Instrument, string> = {
  guitar: 'border-guitar text-guitar',
  bass: 'border-bass text-bass',
  keyboard: 'border-keyboard text-keyboard',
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
