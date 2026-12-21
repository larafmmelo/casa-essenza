import type { Box, BillingFrequency, Subscription, SubscriptionPlan } from '../types/api'
import { request } from './apiClient'

export function listSubscriptions(token: string): Promise<Subscription[]> {
  return request<Subscription[]>('/subscriptions', { token })
}

export function createSubscription(
  token: string,
  plan: SubscriptionPlan,
  frequency: BillingFrequency,
): Promise<Subscription> {
  return request<Subscription>('/subscriptions', { method: 'POST', token, body: { plan, frequency } })
}

export type SubscriptionAction = 'pause' | 'resume' | 'cancel'

export function changeSubscription(token: string, id: number, action: SubscriptionAction): Promise<Subscription> {
  return request<Subscription>(`/subscriptions/${id}/${action}`, { method: 'POST', token })
}

export function listBoxes(token: string, subscriptionId: number): Promise<Box[]> {
  return request<Box[]>(`/subscriptions/${subscriptionId}/boxes`, { token })
}

// A janela de 48 horas é conferida no servidor. A interface só mostra o estado que a API informa.
export function swapItem(token: string, boxId: number, itemId: number, substituteProductId: number): Promise<Box> {
  return request<Box>(`/boxes/${boxId}/items/${itemId}/swap`, {
    method: 'POST',
    token,
    body: { substitute_product_id: substituteProductId },
  })
}
