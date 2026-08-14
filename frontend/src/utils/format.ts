export function formatConfidence(score: number): string {
  return `${Math.round(score * 100)}%`
}

// Convenção de apresentação (7h→12h→5h, 11 posições) — espelha
// tone_matcher.presentation.knob_card.clock_position (Python), validada
// contra o PDF de referência do usuário. Não é spec mecânica do
// fabricante — NUX MG-30/M-VAVE Tank-B não documentam ângulo de knob.
const CLOCK_SEQUENCE = ['7h', '8h', '9h', '10h', '11h', '12h', '1h', '2h', '3h', '4h', '5h']

export function clockPosition(percent: number): string {
  const clamped = Math.max(0, Math.min(100, percent))
  const index = Math.round((clamped / 100) * (CLOCK_SEQUENCE.length - 1))
  return CLOCK_SEQUENCE[index]
}

const NON_PERCENT_PARAMS = new Set(['model', 'type', 'slot'])

export function isPercentParam(key: string, value: number | string): value is number {
  return typeof value === 'number' && !key.endsWith('_db') && !NON_PERCENT_PARAMS.has(key)
}
