import type { TastingEntry } from '../types/api'
import { request } from './apiClient'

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
