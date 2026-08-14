import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { Knob } from './Knob'

describe('Knob', () => {
  it('renders the hour label and param name when active', () => {
    render(<Knob label="9h" active percent={17} name="gain" />)

    expect(screen.getByText('9h')).toBeInTheDocument()
    expect(screen.getByText('gain')).toBeInTheDocument()
  })

  it('rotates the needle to the angle matching the percent (50% -> 0deg, pointer up)', () => {
    render(<Knob label="12h" active percent={50} name="level" />)

    const needle = screen.getByTestId('knob').querySelector('[aria-hidden="true"]')
    expect(needle).toHaveStyle({ transform: 'translate(-50%, -100%) rotate(0deg)' })
  })

  it('does not render a needle when inactive (OFF/N-D)', () => {
    render(<Knob label="OFF" active={false} percent={0} name="tuner_mute" />)

    expect(screen.getByTestId('knob').querySelector('[aria-hidden="true"]')).not.toBeInTheDocument()
  })
})
