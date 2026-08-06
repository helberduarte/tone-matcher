import { describe, expect, it } from 'vitest'
import { formatConfidence } from './format'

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
