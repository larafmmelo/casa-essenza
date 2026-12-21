import type { PairingResponse } from '../types/api'
import { request } from './apiClient'

export interface PairingInput {
  occasion: string
  dish: string
  time_of_day: string
  flavor: string
}

export function fetchPairing(input: PairingInput): Promise<PairingResponse> {
  const params = new URLSearchParams({ ...input })
  return request<PairingResponse>(`/pairing/recommendations?${params.toString()}`)
}
