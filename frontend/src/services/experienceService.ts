import type { BrewRecipe, PlaylistTrack } from '../types/api'
import { ApiError, request } from './apiClient'

export async function fetchBrewRecipe(productId: number): Promise<BrewRecipe | null> {
  try {
    return await request<BrewRecipe>(`/products/${productId}/brew-recipe`)
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null
    throw error
  }
}

export function fetchPlaylist(): Promise<PlaylistTrack[]> {
  return request<PlaylistTrack[]>('/playlist/tracks')
}
