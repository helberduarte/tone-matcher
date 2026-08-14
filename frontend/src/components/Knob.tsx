const MIN_ANGLE_DEG = -150
const SWEEP_DEG = 300

export interface KnobProps {
  /** Rótulo no topo: hora ("9h"), "OFF" (bloco desligado) ou "N/D" (param não numérico). */
  label: string
  /** false para bloco desligado ou param sem valor 0-100% — knob cinza, sem ponteiro. */
  active: boolean
  /** 0-100, só usado quando active=true, define o ângulo do ponteiro. */
  percent: number
  /** Legenda embaixo do knob — nome do parâmetro (e valor bruto quando não é %). */
  name: string
}

export function Knob({ label, active, percent, name }: KnobProps) {
  const clamped = Math.max(0, Math.min(100, percent))
  const angle = MIN_ANGLE_DEG + (clamped / 100) * SWEEP_DEG

  return (
    <div className="w-16 text-center" data-testid="knob">
      <span
        className={`block font-mono text-[11px] font-bold tracking-wide ${active ? 'text-slate-100' : 'text-slate-600'}`}
      >
        {label}
      </span>
      <div
        className={`relative mx-auto mt-1.5 h-14 w-14 rounded-full ${
          active
            ? 'bg-gradient-to-br from-white to-slate-300 shadow-[0_2px_6px_rgba(0,0,0,0.5)]'
            : 'bg-surface-raised ring-1 ring-border-subtle'
        }`}
      >
        {active && (
          <span
            aria-hidden="true"
            className="absolute top-1/2 left-1/2 h-[22px] w-[3px] -translate-x-1/2 -translate-y-full rounded bg-rose-600"
            style={{ transform: `translate(-50%, -100%) rotate(${angle}deg)` }}
          />
        )}
      </div>
      <span className="mt-1.5 block text-[9.5px] leading-tight tracking-wide text-slate-400 uppercase">
        {name}
      </span>
    </div>
  )
}
