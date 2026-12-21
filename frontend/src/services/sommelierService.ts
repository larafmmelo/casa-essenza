import type { SommelierAnswer } from '../types/api'
import { request } from './apiClient'

export function askSommelier(token: string, question: string): Promise<SommelierAnswer> {
  return request<SommelierAnswer>('/sommelier/ask', { method: 'POST', token, body: { question } })
}
