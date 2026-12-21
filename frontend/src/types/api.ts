// Espelha o schema HealthResponse do backend (backend/app/schemas/health.py).
export interface HealthResponse {
  status: string
  app_name: string
  environment: string
}
