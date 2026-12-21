import type { CurrentUser, TokenResponse } from '../types/api'
import { request } from './apiClient'

export function login(email: string, password: string): Promise<TokenResponse> {
  return request<TokenResponse>('/auth/login', { method: 'POST', body: { email, password } })
}

export function register(fullName: string, email: string, password: string): Promise<CurrentUser> {
  return request<CurrentUser>('/auth/register', {
    method: 'POST',
    body: { full_name: fullName, email, password },
  })
}

export function fetchMe(token: string): Promise<CurrentUser> {
  return request<CurrentUser>('/auth/me', { token })
}
