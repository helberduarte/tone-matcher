import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, fetchHealth, fetchPatch, postMatch } from './client'

function mockFetchOnce(response: { ok: boolean; status: number; json: () => Promise<unknown> }) {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue(response as unknown as Response),
  )
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('fetchHealth', () => {
  it('returns the parsed payload when the response is ok', async () => {
    mockFetchOnce({ ok: true, status: 200, json: async () => ({ status: 'ok' }) })

    const result = await fetchHealth()

    expect(result).toEqual({ status: 'ok' })
  })

  it('throws ApiError when the response is not ok', async () => {
    mockFetchOnce({ ok: false, status: 500, json: async () => ({}) })

    await expect(fetchHealth()).rejects.toBeInstanceOf(ApiError)
  })
})

describe('fetchPatch', () => {
  it('returns null when the patch has not been generated yet (404)', async () => {
    mockFetchOnce({ ok: false, status: 404, json: async () => ({}) })

    const result = await fetchPatch('guitar')

    expect(result).toBeNull()
  })

  it('returns the parsed patch json on success', async () => {
    const payload = { device: 'NUX MG-30', blocks: [], confidence_score: 0.9, warning: null }
    mockFetchOnce({ ok: true, status: 200, json: async () => payload })

    const result = await fetchPatch('guitar')

    expect(result).toEqual(payload)
  })

  it('throws ApiError for unexpected error statuses', async () => {
    mockFetchOnce({ ok: false, status: 500, json: async () => ({}) })

    await expect(fetchPatch('bass')).rejects.toBeInstanceOf(ApiError)
  })
})

describe('postMatch', () => {
  it('returns the result and warning on success', async () => {
    const payload = {
      result: { device: 'NUX MG-30', blocks: [], confidence_score: 0.9, warning: null },
      warning: null,
    }
    mockFetchOnce({ ok: true, status: 200, json: async () => payload })

    const result = await postMatch({ instrument: 'guitar', youtube_url: 'https://youtu.be/x' })

    expect(result).toEqual(payload)
  })

  it('throws ApiError with the backend detail message on 400', async () => {
    mockFetchOnce({
      ok: false,
      status: 400,
      json: async () => ({ detail: 'Nenhum preset .sf2 indexado.' }),
    })

    await expect(postMatch({ instrument: 'keyboard' })).rejects.toMatchObject({
      status: 400,
      message: 'Nenhum preset .sf2 indexado.',
    })
  })

  it('throws ApiError with a fallback message when the body has no detail', async () => {
    mockFetchOnce({ ok: false, status: 422, json: async () => ({}) })

    await expect(postMatch({ instrument: 'guitar' })).rejects.toMatchObject({
      status: 422,
      message: 'Falha ao analisar (HTTP 422).',
    })
  })
})
