import { ApiError, request } from './apiClient'
import type { TastingEntry } from '../types/api'

export function listTastingEntries(token: string): Promise<TastingEntry[]> {
  return request<TastingEntry[]>('/tasting-notes', { token })
}

export interface TastingInput {
  product_id: number
  rating: number
  sensory_notes: string
  occasion: string
  companion: string
}

export function createTastingEntry(token: string, input: TastingInput): Promise<TastingEntry> {
  return request<TastingEntry>('/tasting-notes', { method: 'POST', token, body: input })
}

export function uploadTastingPhoto(token: string, entryId: number, file: File): Promise<TastingEntry> {
  const formData = new FormData()
  formData.append('file', file)
  return request<TastingEntry>(`/tasting-notes/${entryId}/photo`, { method: 'POST', token, formData })
}

// A foto exige o token, então é buscada como blob (o <img> não envia cabeçalhos).
export async function fetchTastingPhoto(token: string, entryId: number): Promise<Blob> {
  const response = await fetch(`/api/tasting-notes/${entryId}/photo`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) throw new ApiError('Não foi possível carregar a foto.', response.status)
  return response.blob()
}
