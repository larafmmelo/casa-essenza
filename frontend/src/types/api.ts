// Espelham os schemas do backend (backend/app/schemas). Mantenha os nomes iguais aos da API.

export interface HealthResponse {
  status: string
  app_name: string
  environment: string
}

export type Role = 'ASSINANTE' | 'ADMIN'

export interface CurrentUser {
  id: number
  full_name: string
  email: string
  role: Role
  created_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
}

export type ProductType = 'WINE' | 'COFFEE'

export interface Producer {
  id: number
  name: string
}

export interface Region {
  id: number
  name: string
  country: string
}

export interface Product {
  id: number
  product_type: ProductType
  name: string
  producer: Producer
  region: Region
  origin_country: string
  lot_or_vintage: string
  tasting_notes: string[]
  preparation: string
  harmonization_suggestion: string
  acidity: number
  body: number
  sweetness: number
  intensity: number
  complexity: number
  is_active: boolean
}

export interface PalateProfile {
  acidity: number
  body: number
  sweetness: number
  intensity: number
  complexity: number
  updated_at: string
}

export type PalateDimension = 'acidity' | 'body' | 'sweetness' | 'intensity' | 'complexity'

export interface ProductMatch {
  product: Product
  match_percent: number
}

export type SubscriptionPlan = 'WINE' | 'COFFEE' | 'DUO'
export type BillingFrequency = 'MONTHLY' | 'SEMIANNUAL' | 'ANNUAL'
export type SubscriptionStatus = 'ATIVA' | 'PAUSADA' | 'CANCELADA'

export interface Subscription {
  id: number
  user_id: number
  plan: SubscriptionPlan
  frequency: BillingFrequency
  status: SubscriptionStatus
  next_billing_date: string
  created_at: string
}

export type BoxStatus = 'CURADA' | 'MONTADA' | 'EM_TRANSITO' | 'ENTREGUE'

export interface BoxItem {
  id: number
  product: Product
}

export interface Box {
  id: number
  subscription_id: number
  edition_number: number
  status: BoxStatus
  curated_at: string
  swap_deadline: string
  swap_open: boolean
  items: BoxItem[]
}

export interface TastingEntry {
  id: number
  product: Product
  rating: number
  sensory_notes: string
  occasion: string
  companion: string
  has_photo: boolean
  created_at: string
  updated_at: string
}

export interface PairingSuggestion {
  product: Product
  match_percent: number
  justification: string[]
}

export interface PairingResponse {
  wine: PairingSuggestion | null
  coffee: PairingSuggestion | null
}

export interface BrewStep {
  name: string
  seconds: number
  water_ml: number
}

export interface BrewRecipe {
  product_id: number
  method: string
  coffee_grams: number
  water_ml: number
  steps: BrewStep[]
}

export interface PlaylistTrack {
  id: number
  title: string
  artist: string
  occasion: string | null
  product_id: number | null
  external_url: string | null
  is_demonstration: boolean
}

export interface SommelierAnswer {
  mode: string
  answer: string
  insufficient_data: boolean
  sources: Product[]
  unsupported_criteria: string[]
}

export interface AdminOverview {
  active_subscribers: number
  paused_subscriptions: number
  swap_rate_percent: number
  boxes_curated: number
  swaps: number
}

export interface ProductRating {
  product_id: number
  name: string
  average_rating: number
  entries: number
}

export type ChurnLevel = 'BAIXO' | 'MEDIO' | 'ALTO'

export interface ChurnRisk {
  subscription_id: number
  user_id: number
  points: number
  level: ChurnLevel
  signals: string[]
}

export interface AdminSubscription {
  id: number
  user_id: number
  plan: SubscriptionPlan
  frequency: BillingFrequency
  status: SubscriptionStatus
  next_billing_date: string
  created_at: string
}
