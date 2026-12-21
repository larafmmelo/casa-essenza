import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import type { Role } from '../types/api'
import { StateMessage } from './StateMessage'

interface Props {
  role?: Role
}

// Rotas protegidas. Sem sessão, manda para o login e guarda a página pedida para voltar depois.
export function RequireAuth({ role }: Props) {
  const { status, user } = useAuth()
  const location = useLocation()

  if (status === 'loading') {
    return <StateMessage tone="loading" title="Verificando sua sessão…" />
  }
  if (status === 'anonymous' || !user) {
    return <Navigate to="/entrar" replace state={{ from: location.pathname }} />
  }
  if (role && user.role !== role) {
    return (
      <StateMessage tone="error" title="Esta área é restrita a administradores.">
        Se você acredita que deveria ter acesso, fale com a equipe da CASA ESSENZA.
      </StateMessage>
    )
  }
  return <Outlet />
}
