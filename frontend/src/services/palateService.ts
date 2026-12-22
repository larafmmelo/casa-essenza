import type { PalateProfile, ProductMatch } from '../types/api'
import { ApiError, request } from './apiClient'

// Perfil ainda não configurado: a API responde 404. Devolvemos null em vez de erro.
export async function fetchPalateProfile(token: string): Promise<PalateProfile | null> {
  try {
    return await request<PalateProfile>('/palate-profile', { token })
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null
    throw error
  }
}

export function savePalateProfile(token: string, profile: Omit<PalateProfile, 'updated_at'>): Promise<PalateProfile> {
  return request<PalateProfile>('/palate-profile', { method: 'PUT', token, body: profile })
}

export function fetchMatches(token: string): Promise<ProductMatch[]> {
  return request<ProductMatch[]>('/palate-profile/matches', { token })
}
