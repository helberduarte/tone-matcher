import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { AnalyzeScreen } from './Analyze'
import { ApiError, postMatch } from '../api/client'

vi.mock('../api/client', async () => {
  const actual = await vi.importActual<typeof import('../api/client')>('../api/client')
  return { ...actual, postMatch: vi.fn() }
})

const mockedPostMatch = vi.mocked(postMatch)

describe('AnalyzeScreen', () => {
  it('submits the form with the filled fields and renders the result panel', async () => {
    mockedPostMatch.mockResolvedValue({
      result: { device: 'NUX MG-30', blocks: [], confidence_score: 0.86, warning: null },
      warning: null,
    })
    const user = userEvent.setup()

    render(<AnalyzeScreen />)

    await user.type(screen.getByLabelText(/link do youtube/i), 'https://youtu.be/x')
    await user.type(screen.getByLabelText(/início/i), '01:15')
    await user.type(screen.getByLabelText(/fim/i), '02:33')
    await user.click(screen.getByRole('button', { name: /analisar/i }))

    await waitFor(() => expect(screen.getByTestId('result-panel')).toBeInTheDocument())

    expect(mockedPostMatch).toHaveBeenCalledWith({
      instrument: 'guitar',
      youtube_url: 'https://youtu.be/x',
      input_path: undefined,
      start: '01:15',
      end: '02:33',
    })
    expect(screen.getByText('NUX MG-30')).toBeInTheDocument()
  })

  it('shows the routing warning from the response even when the match succeeds', async () => {
    mockedPostMatch.mockResolvedValue({
      result: { device: 'NUX MG-30', blocks: [], confidence_score: 0.7, warning: null },
      warning: "Via LOCAL: usando o stem 'other' (aproximado).",
    })
    const user = userEvent.setup()

    render(<AnalyzeScreen />)

    await user.click(screen.getByRole('button', { name: /analisar/i }))

    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent(
        "Via LOCAL: usando o stem 'other' (aproximado).",
      ),
    )
  })

  it('shows the backend error detail when the match fails', async () => {
    mockedPostMatch.mockRejectedValue(new ApiError(400, 'Nenhum preset .sf2 indexado.'))
    const user = userEvent.setup()

    render(<AnalyzeScreen />)

    await user.click(screen.getByRole('button', { name: /analisar/i }))

    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('Nenhum preset .sf2 indexado.'),
    )
  })
})
