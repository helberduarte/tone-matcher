import {
  isKeyboardPatch,
  type EffectsGuide,
  type Instrument,
  type PatchResponse,
  type PedalBlock,
  type PedalPatch,
} from '../types'
import { clockPosition, formatConfidence, isPercentParam } from '../utils/format'
import { Knob } from './Knob'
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

const TAB_ACTIVE_CLASS: Record<Instrument, string> = {
  guitar: 'border-transparent bg-guitar text-black',
  bass: 'border-transparent bg-bass text-black',
  keyboard: 'border-transparent bg-keyboard text-black',
}

/** Um bloco desligado ou sem params vira um único knob "OFF"/"N/D" — cada
 * param numérico 0-100% do bloco vira um knob com ponteiro girado (mesma
 * fórmula de tone_matcher.presentation.knob_card.clock_position); params
 * não percentuais (ex.: threshold_db, model) viram knob "N/D" com o valor
 * bruto na legenda — nunca inventa uma hora pra eles. */
function BlockKnobs({ block }: { block: PedalBlock }) {
  if (!block.enabled) {
    return <Knob label="OFF" active={false} percent={0} name={block.block_id} />
  }

  const entries = Object.entries(block.params)
  if (entries.length === 0) {
    return <Knob label="N/D" active={false} percent={0} name={block.block_id} />
  }

  return (
    <>
      {entries.map(([key, value]) =>
        isPercentParam(key, value) ? (
          <Knob key={key} label={clockPosition(value)} active percent={value} name={key} />
        ) : (
          <Knob key={key} label="N/D" active={false} percent={0} name={`${key}: ${value}`} />
        ),
      )}
    </>
  )
}

function PedalKnobPanel({ patch, instrument }: { patch: PedalPatch; instrument: Instrument }) {
  return (
    <>
      <div className="mt-4 flex flex-wrap gap-4" data-testid="knob-panel">
        {patch.blocks.map((block) => (
          <BlockKnobs key={block.block_id} block={block} />
        ))}
      </div>
      <div className="mt-5 flex flex-wrap gap-2">
        {patch.blocks.map((block) => (
          <span
            key={block.block_id}
            className={`rounded-lg border px-3 py-1 font-mono text-[10px] tracking-wider uppercase ${
              block.enabled ? TAB_ACTIVE_CLASS[instrument] : 'border-border-subtle text-slate-600'
            }`}
          >
            {block.block_id}
          </span>
        ))}
      </div>
    </>
  )
}

function KeyboardKnobPanel({ guide }: { guide: EffectsGuide }) {
  return (
    <div className="mt-4 flex flex-wrap gap-4" data-testid="knob-panel">
      <Knob
        label="N/D"
        active={false}
        percent={0}
        name={`TB Reverb v4 — estilo: ${guide.reverb_type} (buscar preset)`}
      />
      <Knob
        label={clockPosition(guide.reverb_mix_pct)}
        active
        percent={guide.reverb_mix_pct}
        name="reverb mix"
      />
      <Knob
        label="N/D"
        active={false}
        percent={0}
        name={`reverb decay: ${guide.reverb_decay_s}s`}
      />
      <Knob
        label="N/D"
        active={false}
        percent={0}
        name={`TB EQ v4 — Low/High Cut: ${guide.low_cut_hz}–${guide.high_cut_hz}Hz`}
      />
      <Knob
        label="N/D"
        active={false}
        percent={0}
        name={`TB Compressor v4 — ${guide.comp_character}: ${guide.comp_ratio}:1, attack ${guide.comp_attack_ms}ms`}
      />
    </div>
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

          <h3 className="mt-6 text-sm font-semibold text-slate-300">
            Audio Evolution Mobile (knob virtual — sem knobs de tom no XPS-10)
          </h3>
          <KeyboardKnobPanel guide={patch.effects_guide} />
          <p className="mt-4 text-sm text-slate-400">{patch.effects_guide.notes}</p>
        </>
      ) : (
        <>
          <h2 className={`text-lg font-semibold ${accentText}`}>{patch.device}</h2>
          <dl className="mt-4">
            <Row label="Confiança" value={formatConfidence(patch.confidence_score)} />
          </dl>
          {patch.warning && <WarningBanner text={patch.warning} />}

          <h3 className="mt-6 text-sm font-semibold text-slate-300">Painel</h3>
          <PedalKnobPanel patch={patch} instrument={instrument} />
        </>
      )}
    </div>
  )
}
