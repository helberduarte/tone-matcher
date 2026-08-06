import { isKeyboardPatch, type Instrument, type PatchResponse } from '../types'
import { formatConfidence } from '../utils/format'
import { Row, WarningBanner } from './primitives'

interface ResultPanelProps {
  instrument: Instrument
  patch: PatchResponse
}

const ACCENT_CLASS: Record<Instrument, string> = {
  guitar: 'border-guitar',
  bass: 'border-bass',
  keyboard: 'border-keyboard',
}

const ACCENT_TEXT_CLASS: Record<Instrument, string> = {
  guitar: 'text-guitar',
  bass: 'text-bass',
  keyboard: 'text-keyboard',
}

function BlockRow({ blockId, enabled, params }: { blockId: string; enabled: boolean; params: Record<string, number | string> }) {
  const paramEntries = Object.entries(params)
  return (
    <li className="flex items-start justify-between gap-4 border-t border-border-subtle py-2 first:border-t-0">
      <div className="flex items-center gap-2">
        <span
          className={`h-2 w-2 rounded-full ${enabled ? 'bg-emerald-400' : 'bg-slate-700'}`}
          aria-hidden="true"
        />
        <span className={`text-sm font-medium ${enabled ? 'text-slate-100' : 'text-slate-500'}`}>
          {blockId}
        </span>
      </div>
      {paramEntries.length > 0 && (
        <span className="text-right text-xs text-slate-400">
          {paramEntries.map(([key, value]) => `${key}: ${value}`).join(' · ')}
        </span>
      )}
    </li>
  )
}

export function ResultPanel({ instrument, patch }: ResultPanelProps) {
  const accent = ACCENT_CLASS[instrument]
  const accentText = ACCENT_TEXT_CLASS[instrument]

  return (
    <div
      className={`rounded-xl border-2 bg-surface-raised p-6 ${accent}`}
      data-testid="result-panel"
    >
      {isKeyboardPatch(patch) ? (
        <>
          <h2 className={`text-lg font-semibold ${accentText}`}>{patch.match.preset_name}</h2>
          <dl className="mt-4 space-y-2">
            <Row label="Confiança" value={formatConfidence(patch.match.confidence_score)} />
            <Row label="Arquivo .sf2" value={patch.match.sf2_path} />
            <Row label="Banco / Programa" value={`${patch.match.bank} / ${patch.match.program}`} />
          </dl>
          {patch.match.warning && <WarningBanner text={patch.match.warning} />}

          <h3 className="mt-6 text-sm font-semibold text-slate-300">Guia de efeitos (Audio Evolution Mobile)</h3>
          <dl className="mt-3 space-y-2">
            <Row label="Reverb decay" value={`${patch.effects_guide.reverb_decay_s}s`} />
            <Row label="Reverb mix" value={`${patch.effects_guide.reverb_mix_pct}%`} />
            <Row
              label="Filtro"
              value={`${patch.effects_guide.low_cut_hz}Hz – ${patch.effects_guide.high_cut_hz}Hz`}
            />
          </dl>
          <p className="mt-3 text-sm text-slate-400">{patch.effects_guide.notes}</p>
        </>
      ) : (
        <>
          <h2 className={`text-lg font-semibold ${accentText}`}>{patch.device}</h2>
          <dl className="mt-4">
            <Row label="Confiança" value={formatConfidence(patch.confidence_score)} />
          </dl>
          {patch.warning && <WarningBanner text={patch.warning} />}

          <h3 className="mt-6 text-sm font-semibold text-slate-300">Blocos</h3>
          <ul className="mt-2">
            {patch.blocks.map((block) => (
              <BlockRow
                key={block.block_id}
                blockId={block.block_id}
                enabled={block.enabled}
                params={block.params}
              />
            ))}
          </ul>
        </>
      )}
    </div>
  )
}
