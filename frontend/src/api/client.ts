import type { Instrument, PatchResponse } from '../types'

const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export interface HealthResponse {
  status: string
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/health`)
  if (!response.ok) {
    throw new ApiError(response.status, 'Falha ao consultar /health.')
  }
  return response.json() as Promise<HealthResponse>
}

export async function fetchPatch(instrument: Instrument): Promise<PatchResponse | null> {
  const response = await fetch(`${API_BASE_URL}/patches/${instrument}`)
  if (response.status === 404) {
    return null
  }
  if (!response.ok) {
    throw new ApiError(response.status, `Falha ao buscar patch de '${instrument}'.`)
  }
  return response.json() as Promise<PatchResponse>
}
