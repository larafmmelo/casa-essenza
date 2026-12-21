import type { HealthResponse } from '../types/api'
import { requestJson } from './apiClient'

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/health')
}
