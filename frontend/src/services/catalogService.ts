import type { Producer, Product, ProductType, Region } from '../types/api'
import { request } from './apiClient'

export function listProducts(productType?: ProductType): Promise<Product[]> {
  const query = productType ? `?product_type=${productType}` : ''
  return request<Product[]>(`/products${query}`)
}

export function getProduct(productId: number): Promise<Product> {
  return request<Product>(`/products/${productId}`)
}

export interface ProductInput {
  product_type: ProductType
  name: string
  producer_id: number
  region_id: number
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
}

export function createProduct(token: string, input: ProductInput): Promise<Product> {
  return request<Product>('/products', { method: 'POST', token, body: input })
}

export function deactivateProduct(token: string, productId: number): Promise<void> {
  return request<void>(`/products/${productId}`, { method: 'DELETE', token })
}

export function listProducers(): Promise<Producer[]> {
  return request<Producer[]>('/producers')
}

export function listRegions(): Promise<Region[]> {
  return request<Region[]>('/regions')
}

export function createProducer(token: string, name: string): Promise<Producer> {
  return request<Producer>('/producers', { method: 'POST', token, body: { name } })
}

export function createRegion(token: string, name: string, country: string): Promise<Region> {
  return request<Region>('/regions', { method: 'POST', token, body: { name, country } })
}
