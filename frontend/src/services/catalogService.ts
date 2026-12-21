import type { Product, ProductType } from '../types/api'
import { request } from './apiClient'

export function listProducts(productType?: ProductType): Promise<Product[]> {
  const query = productType ? `?product_type=${productType}` : ''
  return request<Product[]>(`/products${query}`)
}

export function getProduct(productId: number): Promise<Product> {
  return request<Product>(`/products/${productId}`)
}
