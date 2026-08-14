import { describe, expect, it } from 'vitest'
import { clockPosition, formatConfidence, isPercentParam } from './format'

describe('formatConfidence', () => {
  it('rounds a fractional score to a whole percentage', () => {
    expect(formatConfidence(0.8619703837692687)).toBe('86%')
  })

  it('formats zero as 0%', () => {
    expect(formatConfidence(0)).toBe('0%')
  })

  it('formats full confidence as 100%', () => {
    expect(formatConfidence(1)).toBe('100%')
  })
})

describe('clockPosition', () => {
  // Validado contra o PDF de referência (Tank_B_Presets_Customizados) e o
  // mesmo cálculo em Python (tone_matcher.presentation.knob_card).
  it.each([
    [0, '7h'],
    [33, '10h'],
    [42, '11h'],
    [50, '12h'],
    [58, '1h'],
    [67, '2h'],
    [75, '3h'],
    [100, '5h'],
  ])('maps %i%% to %s', (percent, expected) => {
    expect(clockPosition(percent)).toBe(expected)
  })

  it('clamps out-of-range values', () => {
    expect(clockPosition(-10)).toBe('7h')
    expect(clockPosition(150)).toBe('5h')
  })

  it('rounds ties up, matching Python clock_position() byte-for-byte', () => {
    // Regressão de um bug real: bass=5% deu "7h" no .md (Python round()
    // usava banker's rounding) mas "8h" no browser (Math.round() sempre
    // arredonda .5 pra cima). Corrigido nos dois lados para round-half-up.
    expect(clockPosition(5)).toBe('8h')
  })
})

describe('isPercentParam', () => {
  it('treats plain numeric params as percent', () => {
    expect(isPercentParam('gain', 17)).toBe(true)
  })

  it('excludes _db suffixed params', () => {
    expect(isPercentParam('threshold_db', -40)).toBe(false)
  })

  it('excludes model/type/slot regardless of value type', () => {
    expect(isPercentParam('model', 'Plexi 100W')).toBe(false)
    expect(isPercentParam('slot', 3)).toBe(false)
  })

  it('excludes non-numeric values', () => {
    expect(isPercentParam('gain', 'Off')).toBe(false)
  })
})
