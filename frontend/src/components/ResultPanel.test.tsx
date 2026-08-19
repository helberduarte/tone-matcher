import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { ResultPanel } from './ResultPanel'
import type { KeyboardPatch, PedalPatch } from '../types'

describe('ResultPanel', () => {
  it('renders device, confidence, warning and a knob per param for a pedal patch', () => {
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

    const knobPanel = screen.getByTestId('knob-panel')
    // threshold_db não é percentual — vira knob N/D com o valor bruto na legenda
    expect(within(knobPanel).getByText(/threshold_db: -40/)).toBeInTheDocument()
    // WAH está desligado — vira um único knob "OFF"
    expect(within(knobPanel).getByText('WAH')).toBeInTheDocument()
    expect(within(knobPanel).getByText('OFF')).toBeInTheDocument()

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

  it('renders a rotated knob (clock label) for a percent param', () => {
    const patch: PedalPatch = {
      device: 'NUX MG-30',
      blocks: [{ block_id: 'AMP', enabled: true, params: { gain: 50 } }],
      confidence_score: 0.9,
      warning: null,
    }

    render(<ResultPanel instrument="guitar" patch={patch} />)

    const knobPanel = screen.getByTestId('knob-panel')
    expect(within(knobPanel).getByText('12h')).toBeInTheDocument() // 50% -> 12h
    expect(within(knobPanel).getByText('gain')).toBeInTheDocument()
  })

  it('renders preset details, menu selection and effects guide for a keyboard patch', () => {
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
        reverb_type: 'Hall',
        reverb_decay_s: 1.2,
        reverb_mix_pct: 50,
        low_cut_hz: 80,
        high_cut_hz: 12000,
        comp_threshold_db: -18.0,
        comp_ratio: 3.0,
        comp_attack_ms: 15,
        comp_release_ms: 100,
        comp_character: 'Complex',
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

    // reverb mix é o único knob virtual com % do teclado (XPS-10 não tem knobs de tom)
    const knobPanel = screen.getByTestId('knob-panel')
    expect(within(knobPanel).getByText('12h')).toBeInTheDocument() // 50% -> 12h
    expect(within(knobPanel).getByText('reverb mix')).toBeInTheDocument()
    expect(
      within(knobPanel).getByText('TB Reverb v4 — estilo: Hall (buscar preset)'),
    ).toBeInTheDocument()
    expect(
      within(knobPanel).getByText('TB Compressor v4 — Complex: 3:1, attack 15ms'),
    ).toBeInTheDocument()
  })
})
