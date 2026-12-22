import type { AdminOverview, AdminSubscription, Box, BoxStatus, ChurnRisk, ProductRating, SubscriptionStatus } from '../types/api'
import { request } from './apiClient'

export function fetchOverview(token: string): Promise<AdminOverview> {
  return request<AdminOverview>('/admin/metrics', { token })
}

export function fetchProductRatings(token: string): Promise<ProductRating[]> {
  return request<ProductRating[]>('/admin/metrics/product-ratings', { token })
}

export function fetchChurnRisk(token: string): Promise<ChurnRisk[]> {
  return request<ChurnRisk[]>('/admin/churn-risk', { token })
}

export function fetchAdminSubscriptions(token: string, status?: SubscriptionStatus): Promise<AdminSubscription[]> {
  const query = status ? `?status=${status}` : ''
  return request<AdminSubscription[]>(`/admin/subscriptions${query}`, { token })
}

export function curateBox(token: string, subscriptionId: number): Promise<Box> {
  return request<Box>(`/subscriptions/${subscriptionId}/boxes`, { method: 'POST', token })
}

export function advanceBoxStatus(token: string, boxId: number, status: BoxStatus): Promise<Box> {
  return request<Box>(`/boxes/${boxId}/status`, { method: 'POST', token, body: { status } })
}
