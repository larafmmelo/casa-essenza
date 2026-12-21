import type { BoxStatus, BillingFrequency, ChurnLevel, ProductType, SubscriptionPlan, SubscriptionStatus } from '../types/api'

export const productTypeLabel: Record<ProductType, string> = { WINE: 'Vinho', COFFEE: 'Café' }

export const planLabel: Record<SubscriptionPlan, string> = {
  WINE: 'Vinhos',
  COFFEE: 'Cafés',
  DUO: 'Duo (vinho e café)',
}

export const frequencyLabel: Record<BillingFrequency, string> = {
  MONTHLY: 'Mensal',
  SEMIANNUAL: 'Semestral',
  ANNUAL: 'Anual',
}

export const subscriptionStatusLabel: Record<SubscriptionStatus, string> = {
  ATIVA: 'Ativa',
  PAUSADA: 'Pausada',
  CANCELADA: 'Cancelada',
}

export const boxStatusLabel: Record<BoxStatus, string> = {
  CURADA: 'Curada',
  MONTADA: 'Montada',
  EM_TRANSITO: 'Em trânsito',
  ENTREGUE: 'Entregue',
}

export const boxStatusOrder: BoxStatus[] = ['CURADA', 'MONTADA', 'EM_TRANSITO', 'ENTREGUE']

export const churnLevelLabel: Record<ChurnLevel, string> = {
  BAIXO: 'Baixo',
  MEDIO: 'Médio',
  ALTO: 'Alto',
}

export const occasionOptions = [
  { value: 'JANTAR_SEXTA', label: 'Jantar de sexta-feira' },
  { value: 'DOMINGO_CHUVOSO', label: 'Domingo chuvoso' },
  { value: 'TRABALHO_FOCADO', label: 'Trabalho focado' },
  { value: 'CAFE_MANHA_ESPECIAL', label: 'Café da manhã especial' },
]

export const dishOptions = [
  { value: 'MASSA', label: 'Massa' },
  { value: 'RISOTO_LIMAO', label: 'Risoto de limão siciliano' },
  { value: 'CARNE_VERMELHA', label: 'Carne vermelha' },
  { value: 'PEIXE', label: 'Peixe' },
  { value: 'SOBREMESA', label: 'Sobremesa' },
]

export const timeOptions = [
  { value: 'MANHA', label: 'Manhã' },
  { value: 'TARDE', label: 'Tarde' },
  { value: 'NOITE', label: 'Noite' },
]

export const flavorOptions = [
  { value: 'LEVE', label: 'Leve' },
  { value: 'EQUILIBRADO', label: 'Equilibrado' },
  { value: 'INTENSO', label: 'Intenso' },
]

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('pt-BR', { day: '2-digit', month: 'short', year: 'numeric' })
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString('pt-BR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}
