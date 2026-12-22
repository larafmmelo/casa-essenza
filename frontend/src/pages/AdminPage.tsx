import { useState } from 'react'
import type { FormEvent } from 'react'
import { AdminCatalogSection } from '../components/AdminCatalogSection'
import { StateMessage } from '../components/StateMessage'
import { useAuth } from '../hooks/useAuth'
import { messageOf, useAsync } from '../hooks/useAsync'
import { advanceBoxStatus, curateBox, fetchAdminSubscriptions, fetchChurnRisk, fetchOverview, fetchProductRatings } from '../services/adminService'
import { boxStatusLabel, boxStatusOrder, churnLevelLabel, formatDate, planLabel, subscriptionStatusLabel } from '../lib/labels'
import type { BoxStatus, SubscriptionStatus } from '../types/api'

type Feedback = { tone: 'ok' | 'error'; text: string } | null

export function AdminPage() {
  const { token } = useAuth()
  const [feedback, setFeedback] = useState<Feedback>(null)
  const [statusFilter, setStatusFilter] = useState<SubscriptionStatus | ''>('')
  const overview = useAsync(() => (token ? fetchOverview(token) : Promise.reject(new Error('Sessão expirada.'))), [token])
  const churn = useAsync(() => (token ? fetchChurnRisk(token) : Promise.resolve([])), [token])
  const ratings = useAsync(() => (token ? fetchProductRatings(token) : Promise.resolve([])), [token])
  const subscriptions = useAsync(
    () => (token ? fetchAdminSubscriptions(token, statusFilter || undefined) : Promise.resolve([])),
    [token, statusFilter],
  )

  if (!token) return null

  function refreshAll() {
    overview.reload()
    churn.reload()
    subscriptions.reload()
  }

  return (
    <div className="page">
      <p className="eyebrow">Painel administrativo</p>
      <h1 className="page__title">Assinantes, caixas e riscos</h1>
      <p className="page__intro">Indicadores calculados pelo servidor. O risco de cancelamento usa uma regra transparente de pontos, não um modelo de machine learning.</p>

      {feedback && <p className={`feedback ${feedback.tone === 'error' ? 'feedback--error' : ''}`} role={feedback.tone === 'error' ? 'alert' : 'status'}>{feedback.text}</p>}

      <section className="section" aria-labelledby="indicadores">
        <h2 id="indicadores" className="section__title">Indicadores</h2>
        {overview.loading && <StateMessage tone="loading" title="Calculando indicadores…" />}
        {overview.error && <StateMessage tone="error" title="Não consegui carregar os indicadores.">{overview.error}</StateMessage>}
        {overview.data && (
          <div className="stats">
            <Stat label="Assinantes ativos" value={overview.data.active_subscribers} />
            <Stat label="Assinaturas pausadas" value={overview.data.paused_subscriptions} />
            <Stat label="Taxa de troca" value={`${overview.data.swap_rate_percent}%`} />
            <Stat label="Caixas montadas" value={overview.data.boxes_curated} />
          </div>
        )}
      </section>

      <section className="section" aria-labelledby="avaliacoes">
        <h2 id="avaliacoes" className="section__title">Avaliações por lote</h2>
        {ratings.loading && <StateMessage tone="loading" title="Calculando médias…" />}
        {ratings.error && <StateMessage tone="error" title="Não consegui carregar as avaliações.">{ratings.error}</StateMessage>}
        {ratings.data && ratings.data.length === 0 && <StateMessage tone="empty" title="Ainda não há avaliações no diário." />}
        {ratings.data && ratings.data.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th scope="col">Produto</th><th scope="col">Média</th><th scope="col">Avaliações</th></tr></thead>
              <tbody>
                {ratings.data.map((row) => (
                  <tr key={row.product_id}><td>{row.name}</td><td>{row.average_rating.toFixed(2)}</td><td>{row.entries}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="section" aria-labelledby="churn">
        <h2 id="churn" className="section__title">Possíveis riscos de cancelamento</h2>
        <p className="field__hint">Pontos: pausa de 30 dias ou mais (2), duas ou mais avaliações negativas nos últimos 90 dias (2), uma avaliação negativa (1).</p>
        {churn.loading && <StateMessage tone="loading" title="Avaliando riscos…" />}
        {churn.error && <StateMessage tone="error" title="Não consegui avaliar os riscos.">{churn.error}</StateMessage>}
        {churn.data && churn.data.length === 0 && <StateMessage tone="empty" title="Nenhum risco identificado pela regra atual." />}
        {churn.data && churn.data.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th scope="col">Assinatura</th><th scope="col">Nível</th><th scope="col">Pontos</th><th scope="col">Sinais</th></tr></thead>
              <tbody>
                {churn.data.map((risk) => (
                  <tr key={risk.subscription_id}>
                    <td>#{risk.subscription_id}</td>
                    <td><span className={`badge ${risk.level === 'ALTO' ? 'badge--alert' : ''}`}>{churnLevelLabel[risk.level]}</span></td>
                    <td>{risk.points}</td>
                    <td>{risk.signals.join(' ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="section" aria-labelledby="assinaturas">
        <div className="form__row" style={{ justifyContent: 'space-between' }}>
          <h2 id="assinaturas" className="section__title">Assinaturas</h2>
          <label className="field" style={{ minWidth: '12rem' }}>
            <span className="field__label">Filtrar por status</span>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value as SubscriptionStatus | '')}>
              <option value="">Todas</option>
              {(Object.keys(subscriptionStatusLabel) as SubscriptionStatus[]).map((key) => <option key={key} value={key}>{subscriptionStatusLabel[key]}</option>)}
            </select>
          </label>
        </div>
        {subscriptions.loading && <StateMessage tone="loading" title="Carregando assinaturas…" />}
        {subscriptions.error && <StateMessage tone="error" title="Não consegui carregar as assinaturas.">{subscriptions.error}</StateMessage>}
        {subscriptions.data && subscriptions.data.length === 0 && <StateMessage tone="empty" title="Nenhuma assinatura neste filtro." />}
        {subscriptions.data && subscriptions.data.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th scope="col">Nº</th><th scope="col">Assinante</th><th scope="col">Plano</th><th scope="col">Status</th><th scope="col">Próxima cobrança</th><th scope="col">Caixa</th></tr></thead>
              <tbody>
                {subscriptions.data.map((subscription) => (
                  <tr key={subscription.id}>
                    <td>#{subscription.id}</td>
                    <td>#{subscription.user_id}</td>
                    <td>{planLabel[subscription.plan]}</td>
                    <td>{subscriptionStatusLabel[subscription.status]}</td>
                    <td>{formatDate(subscription.next_billing_date)}</td>
                    <td>
                      {subscription.status === 'ATIVA' ? (
                        <button type="button" className="button button--small" onClick={async () => {
                          try {
                            const box = await curateBox(token, subscription.id)
                            setFeedback({ tone: 'ok', text: `Caixa da edição ${box.edition_number} montada para a assinatura #${subscription.id}.` })
                            refreshAll()
                          } catch (error) {
                            setFeedback({ tone: 'error', text: messageOf(error) })
                          }
                        }}>Montar caixa</button>
                      ) : (
                        <span className="field__hint">Só para assinaturas ativas</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <AdminCatalogSection token={token} />

      <BoxStatusForm token={token} onResult={(next) => setFeedback(next)} />
    </div>
  )
}

function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="stat">
      <p className="stat__value">{value}</p>
      <p className="stat__label">{label}</p>
    </div>
  )
}

function BoxStatusForm({ token, onResult }: { token: string; onResult: (feedback: Feedback) => void }) {
  const [boxId, setBoxId] = useState('')
  const [target, setTarget] = useState<BoxStatus>('MONTADA')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const id = Number(boxId)
    if (!Number.isInteger(id) || id <= 0) {
      onResult({ tone: 'error', text: 'Informe o número da caixa.' })
      return
    }
    setSubmitting(true)
    try {
      const box = await advanceBoxStatus(token, id, target)
      onResult({ tone: 'ok', text: `Caixa #${box.id} agora está ${boxStatusLabel[box.status]}.` })
    } catch (error) {
      // A ordem do tracker é conferida no servidor. Erros como "pular etapa" aparecem aqui.
      onResult({ tone: 'error', text: messageOf(error) })
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="section" aria-labelledby="tracker">
      <h2 id="tracker" className="section__title">Tracker de entrega</h2>
      <form className="form" onSubmit={handleSubmit}>
        <label className="field">
          <span className="field__label">Número da caixa</span>
          <input inputMode="numeric" value={boxId} onChange={(e) => setBoxId(e.target.value)} />
        </label>
        <label className="field">
          <span className="field__label">Novo status</span>
          <select value={target} onChange={(e) => setTarget(e.target.value as BoxStatus)}>
            {boxStatusOrder.map((status) => <option key={status} value={status}>{boxStatusLabel[status]}</option>)}
          </select>
        </label>
        <div className="form__row">
          <button type="submit" className="button" disabled={submitting}>{submitting ? 'Atualizando…' : 'Atualizar status'}</button>
        </div>
      </form>
    </section>
  )
}
