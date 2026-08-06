import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { ResultPanel } from './ResultPanel'
import type { KeyboardPatch, PedalPatch } from '../types'

describe('ResultPanel', () => {
  it('renders device, confidence, warning and every block for a pedal patch', () => {
    const patch: PedalPatch = {
      device: 'NUX MG-30',
      blocks: [
        { block_id: 'GATE', enabled: true, params: { threshold_db: -40 } },
        { block_id: 'WAH', enabled: false, params: {} },
      ],
      confidence_score: 0.8619703837692687,
      warning: 'Confiança baixa — ajuste manualmente.',
    }

    render(<ResultPanel instrument="guitar" patch={patch} />)

    expect(screen.getByText('NUX MG-30')).toBeInTheDocument()
    expect(screen.getByText('86%')).toBeInTheDocument()
    expect(screen.getByText('GATE')).toBeInTheDocument()
    expect(screen.getByText('WAH')).toBeInTheDocument()
    expect(screen.getByText(/threshold_db: -40/)).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent('Confiança baixa — ajuste manualmente.')
  })

  it('does not render a warning banner when the pedal patch has none', () => {
    const patch: PedalPatch = {
      device: 'M-VAVE Tank-B',
      blocks: [],
      confidence_score: 0.7,
      warning: null,
    }

    render(<ResultPanel instrument="bass" patch={patch} />)

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('renders preset details and effects guide for a keyboard patch', () => {
    const patch: KeyboardPatch = {
      match: {
        sf2_path: 'a.sf2',
        bank: 0,
        program: 4,
        preset_name: 'Bright EPiano Fast',
        confidence_score: 0.55,
        warning: 'Confiança baixa — trate como ponto de partida.',
      },
      effects_guide: {
        reverb_decay_s: 1.2,
        reverb_mix_pct: 20,
        low_cut_hz: 80,
        high_cut_hz: 12000,
        notes: 'Aplique manualmente no Audio Evolution Mobile.',
      },
    }

    render(<ResultPanel instrument="keyboard" patch={patch} />)

    expect(screen.getByText('Bright EPiano Fast')).toBeInTheDocument()
    expect(screen.getByText('55%')).toBeInTheDocument()
    expect(screen.getByText('a.sf2')).toBeInTheDocument()
    expect(screen.getByText('0 / 4')).toBeInTheDocument()
    expect(screen.getByText('Aplique manualmente no Audio Evolution Mobile.')).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent('Confiança baixa — trate como ponto de partida.')
  })
})
