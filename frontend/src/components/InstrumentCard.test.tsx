import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { InstrumentCard } from './InstrumentCard'
import type { KeyboardPatch, PedalPatch } from '../types'

describe('InstrumentCard', () => {
  it('shows a loading message while status is loading', () => {
    render(<InstrumentCard instrument="guitar" label="Guitarra" status="loading" patch={null} />)

    expect(screen.getByText(/carregando/i)).toBeInTheDocument()
  })

  it('shows the "no patch yet" hint with the CLI command when status is empty', () => {
    render(<InstrumentCard instrument="bass" label="Baixo" status="empty" patch={null} />)

    expect(screen.getByText(/nenhum patch gerado ainda/i)).toBeInTheDocument()
    expect(screen.getByText(/--instrument bass/)).toBeInTheDocument()
  })

  it('shows the error message when status is error', () => {
    render(
      <InstrumentCard
        instrument="guitar"
        label="Guitarra"
        status="error"
        patch={null}
        errorMessage="Falha ao buscar patch de 'guitar'."
      />,
    )

    expect(screen.getByRole('alert')).toHaveTextContent("Falha ao buscar patch de 'guitar'.")
  })

  it('renders device, active block count and confidence for a pedal patch', () => {
    const patch: PedalPatch = {
      device: 'NUX MG-30',
      blocks: [
        { block_id: 'AMP', enabled: true, params: {} },
        { block_id: 'WAH', enabled: false, params: {} },
      ],
      confidence_score: 0.86,
      warning: null,
    }

    render(<InstrumentCard instrument="guitar" label="Guitarra" status="ready" patch={patch} />)

    expect(screen.getByText('NUX MG-30')).toBeInTheDocument()
    expect(screen.getByText('1')).toBeInTheDocument()
    expect(screen.getByText('86%')).toBeInTheDocument()
  })

  it('renders the warning banner when the pedal patch carries one', () => {
    const patch: PedalPatch = {
      device: 'M-VAVE Tank-B',
      blocks: [],
      confidence_score: 0.4,
      warning: 'Confiança baixa — ajuste manualmente.',
    }

    render(<InstrumentCard instrument="bass" label="Baixo" status="ready" patch={patch} />)

    expect(screen.getByRole('alert')).toHaveTextContent('Confiança baixa — ajuste manualmente.')
  })

  it('renders preset name and confidence for a keyboard patch', () => {
    const patch: KeyboardPatch = {
      match: {
        sf2_path: 'a.sf2',
        bank: 0,
        program: 4,
        preset_name: 'Bright EPiano Fast',
        confidence_score: 0.72,
        warning: null,
      },
      effects_guide: {
        reverb_type: 'Room',
        reverb_decay_s: 1.2,
        reverb_mix_pct: 20,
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

    render(<InstrumentCard instrument="keyboard" label="Teclado" status="ready" patch={patch} />)

    expect(screen.getByText('Bright EPiano Fast')).toBeInTheDocument()
    expect(screen.getByText('72%')).toBeInTheDocument()
  })
})
