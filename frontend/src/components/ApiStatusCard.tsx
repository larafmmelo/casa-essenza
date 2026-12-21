import { useEffect, useState } from 'react'
import { fetchHealth } from '../services/healthService'
import type { HealthResponse } from '../types/api'
import './ApiStatusCard.css'

type ApiStatus =
  | { kind: 'loading' }
  | { kind: 'success'; health: HealthResponse }
  | { kind: 'error'; message: string }

export function ApiStatusCard() {
  const [apiStatus, setApiStatus] = useState<ApiStatus>({ kind: 'loading' })

  useEffect(() => {
    let isCurrent = true

    fetchHealth()
      .then((health) => {
        if (isCurrent) setApiStatus({ kind: 'success', health })
      })
      .catch((error: unknown) => {
        if (isCurrent) setApiStatus({ kind: 'error', message: describeError(error) })
      })

    // Em desenvolvimento o StrictMode monta o componente duas vezes;
    // a flag impede que a primeira resposta atualize um componente já desmontado.
    return () => {
      isCurrent = false
    }
  }, [])

  return (
    <section className="api-status-card" aria-labelledby="api-status-title">
      <h2 id="api-status-title" className="api-status-card__title">
        Status da API
      </h2>

      {apiStatus.kind === 'loading' && (
        <p className="api-status-card__text">Verificando conexão...</p>
      )}

      {apiStatus.kind === 'success' && (
        <dl className="api-status-card__details">
          <div>
            <dt>Situação</dt>
            <dd>{apiStatus.health.status}</dd>
          </div>
          <div>
            <dt>Aplicação</dt>
            <dd>{apiStatus.health.app_name}</dd>
          </div>
          <div>
            <dt>Ambiente</dt>
            <dd>{apiStatus.health.environment}</dd>
          </div>
        </dl>
      )}

      {apiStatus.kind === 'error' && (
        <p role="alert" className="api-status-card__text api-status-card__text--error">
          {apiStatus.message}
        </p>
      )}
    </section>
  )
}

function describeError(error: unknown): string {
  return error instanceof Error ? error.message : 'Erro inesperado ao consultar a API.'
}
