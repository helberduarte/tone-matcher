import { render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { LibraryScreen } from './Library'
import { ApiError, fetchPatch } from '../api/client'
import type { Instrument, PatchResponse } from '../types'

vi.mock('../api/client', async () => {
  const actual = await vi.importActual<typeof import('../api/client')>('../api/client')
  return { ...actual, fetchPatch: vi.fn() }
})

const mockedFetchPatch = vi.mocked(fetchPatch)

describe('LibraryScreen', () => {
  it('renders one card per instrument with the resolved patch state', async () => {
    mockedFetchPatch.mockImplementation((instrument: Instrument): Promise<PatchResponse | null> => {
      if (instrument === 'guitar') {
        return Promise.resolve({ device: 'NUX MG-30', blocks: [], confidence_score: 0.9, warning: null })
      }
      if (instrument === 'bass') {
        return Promise.resolve(null)
      }
      return Promise.reject(new ApiError(500, "Falha ao buscar patch de 'keyboard'."))
    })

    render(<LibraryScreen />)

    expect(screen.getByText('Biblioteca de patches')).toBeInTheDocument()

    await waitFor(() => expect(screen.getByText('NUX MG-30')).toBeInTheDocument())
    expect(screen.getByText(/nenhum patch gerado ainda/i)).toBeInTheDocument()
    await waitFor(() =>
      expect(screen.getByText("Falha ao buscar patch de 'keyboard'.")).toBeInTheDocument(),
    )
  })
})
