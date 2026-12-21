import type { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

// Quem já está logado não precisa ver as telas de entrar e cadastrar.
export function AuthLoginRedirect({ children }: { children: ReactNode }) {
  const { status } = useAuth()
  if (status === 'authenticated') return <Navigate to="/assinatura" replace />
  return <>{children}</>
}
