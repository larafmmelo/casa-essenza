import { useState } from 'react'
import type { FormEvent } from 'react'
import { StateMessage } from '../components/StateMessage'
import { useAuth } from '../hooks/useAuth'
import { messageOf, useAsync } from '../hooks/useAsync'
import { boxStatusLabel, formatDate, formatDateTime, frequencyLabel, planLabel, subscriptionStatusLabel } from '../lib/labels'
import { listProducts } from '../services/catalogService'
import { changeSubscription, createSubscription, listBoxes, listSubscriptions, swapItem } from '../services/subscriptionService'
import type { BillingFrequency, Box, Product, Subscription, SubscriptionPlan } from '../types/api'
import type { SubscriptionAction } from '../services/subscriptionService'

export function SubscriptionPage() {
  const { token } = useAuth()
  const subscriptions = useAsync(() => (token ? listSubscriptions(token) : Promise.resolve([])), [token])
  const [createError, setCreateError] = useState<string | null>(null)

  if (!token) return null
  const open = subscriptions.data?.filter((item) => item.status !== 'CANCELADA') ?? []

  async function handleCreate(plan: SubscriptionPlan, frequency: BillingFrequency) {
    setCreateError(null)
    try {
      await createSubscription(token!, plan, frequency)
      subscriptions.reload()
    } catch (error) {
      setCreateError(messageOf(error))
    }
  }

  return (
    <div className="page">
      <p className="eyebrow">Minha assinatura</p>
      <h1 className="page__title">Sua caixa e as trocas</h1>
      <p className="page__intro">
        A curadoria monta a caixa de cada edição. Você pode trocar itens dentro de 48 horas, e o servidor confere esse prazo.
      </p>

      {subscriptions.loading && <StateMessage tone="loading" title="Carregando suas assinaturas…" />}
      {subscriptions.error && (
        <StateMessage tone="error" title="Não consegui carregar suas assinaturas." action={<button type="button" className="button button--small" onClick={subscriptions.reload}>Tentar de novo</button>}>
          {subscriptions.error}
        </StateMessage>
      )}

      {!subscriptions.loading && !subscriptions.error && open.length === 0 && (
        <section className="section" aria-labelledby="nova-assinatura">
          <h2 id="nova-assinatura" className="section__title">Escolha seu plano</h2>
          <NewSubscriptionForm onSubmit={handleCreate} />
          {createError && <p className="feedback feedback--error" role="alert">{createError}</p>}
        </section>
      )}

      {!subscriptions.loading && !subscriptions.error && open.map((subscription) => (
        <SubscriptionCard key={subscription.id} subscription={subscription} token={token} onChanged={subscriptions.reload} />
      ))}
    </div>
  )
}

function NewSubscriptionForm({ onSubmit }: { onSubmit: (plan: SubscriptionPlan, frequency: BillingFrequency) => Promise<void> }) {
  const [plan, setPlan] = useState<SubscriptionPlan>('DUO')
  const [frequency, setFrequency] = useState<BillingFrequency>('MONTHLY')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    await onSubmit(plan, frequency)
    setSubmitting(false)
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <label className="field">
        <span className="field__label">Plano</span>
        <select value={plan} onChange={(e) => setPlan(e.target.value as SubscriptionPlan)}>
          {(Object.keys(planLabel) as SubscriptionPlan[]).map((key) => <option key={key} value={key}>{planLabel[key]}</option>)}
        </select>
      </label>
      <label className="field">
        <span className="field__label">Periodicidade</span>
        <select value={frequency} onChange={(e) => setFrequency(e.target.value as BillingFrequency)}>
          {(Object.keys(frequencyLabel) as BillingFrequency[]).map((key) => <option key={key} value={key}>{frequencyLabel[key]}</option>)}
        </select>
      </label>
      <div className="form__row">
        <button className="button" type="submit" disabled={submitting}>{submitting ? 'Criando…' : 'Criar assinatura'}</button>
      </div>
    </form>
  )
}

function SubscriptionCard({ subscription, token, onChanged }: { subscription: Subscription; token: string; onChanged: () => void }) {
  const [pending, setPending] = useState<SubscriptionAction | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const boxes = useAsync(() => listBoxes(token, subscription.id), [subscription.id, token])

  async function run(action: SubscriptionAction) {
    setActionError(null)
    try {
      await changeSubscription(token, subscription.id, action)
      setPending(null)
      onChanged()
    } catch (error) {
      setActionError(messageOf(error))
    }
  }

  return (
    <section className="section" aria-labelledby={`assinatura-${subscription.id}`}>
      <div className="card" style={{ maxWidth: '40rem' }}>
        <h2 id={`assinatura-${subscription.id}`} className="card__title">{planLabel[subscription.plan]} · {frequencyLabel[subscription.frequency]}</h2>
        <p className="card__meta">Status: {subscriptionStatusLabel[subscription.status]} · Próxima cobrança: {formatDate(subscription.next_billing_date)}</p>
        <div className="form__row">
          {subscription.status === 'ATIVA' && <button type="button" className="button button--small button--ghost" onClick={() => run('pause')}>Pausar</button>}
          {subscription.status === 'PAUSADA' && <button type="button" className="button button--small" onClick={() => run('resume')}>Retomar</button>}
          {pending === 'cancel' ? (
            <>
              <button type="button" className="button button--small" onClick={() => run('cancel')}>Confirmar cancelamento</button>
              <button type="button" className="button button--small button--ghost" onClick={() => setPending(null)}>Manter assinatura</button>
            </>
          ) : (
            <button type="button" className="button button--small button--ghost" onClick={() => setPending('cancel')}>Cancelar assinatura</button>
          )}
        </div>
        {actionError && <p className="feedback feedback--error" role="alert">{actionError}</p>}
      </div>

      <h3 className="section__title" style={{ fontSize: '1.1rem' }}>Caixas</h3>
      {boxes.loading && <StateMessage tone="loading" title="Carregando caixas…" />}
      {boxes.error && <StateMessage tone="error" title="Não consegui carregar as caixas.">{boxes.error}</StateMessage>}
      {!boxes.loading && !boxes.error && boxes.data?.length === 0 && (
        <StateMessage tone="empty" title="Nenhuma caixa montada ainda." >A curadoria monta a primeira caixa assim que o seu perfil estiver pronto.</StateMessage>
      )}
      {boxes.data?.map((box) => <BoxCard key={box.id} box={box} token={token} onChanged={boxes.reload} />)}
    </section>
  )
}

function BoxCard({ box, token, onChanged }: { box: Box; token: string; onChanged: () => void }) {
  const [swapItemId, setSwapItemId] = useState<number | null>(null)
  const [message, setMessage] = useState<{ tone: 'ok' | 'error'; text: string } | null>(null)
  const swapAvailable = box.swap_open && box.status === 'CURADA'

  return (
    <article className="card" style={{ maxWidth: '48rem' }} aria-label={`Caixa ${box.edition_number}`}>
      <h4 className="card__title">Edição {box.edition_number} · {boxStatusLabel[box.status]}</h4>
      <p className="card__meta">
        {swapAvailable
          ? `Troca disponível até ${formatDateTime(box.swap_deadline)}.`
          : 'Janela de troca encerrada para esta caixa.'}
      </p>
      <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'grid', gap: 'var(--space-3)' }}>
        {box.items.map((item) => (
          <li key={item.id} className="card" style={{ gridTemplateColumns: '1fr auto', alignItems: 'center' }}>
            <div>
              <p className="card__title" style={{ fontSize: '1rem' }}>{item.product.name}</p>
              <p className="card__meta">{item.product.producer.name} · {item.product.region.name}</p>
            </div>
            {swapAvailable && (
              <button type="button" className="button button--small button--ghost" onClick={() => setSwapItemId(item.id)} aria-label={`Trocar ${item.product.name}`}>
                Trocar
              </button>
            )}
            {swapItemId === item.id && (
              <SwapPanel
                box={box}
                itemProduct={item.product}
                token={token}
                onCancel={() => setSwapItemId(null)}
                onDone={() => {
                  setSwapItemId(null)
                  setMessage({ tone: 'ok', text: 'Item trocado. A caixa foi atualizada.' })
                  onChanged()
                }}
                onError={(text) => setMessage({ tone: 'error', text })}
              />
            )}
          </li>
        ))}
      </ul>
      {message && <p className={`feedback ${message.tone === 'error' ? 'feedback--error' : ''}`} role={message.tone === 'error' ? 'alert' : 'status'}>{message.text}</p>}
    </article>
  )
}

function SwapPanel({
  box,
  itemProduct,
  token,
  onCancel,
  onDone,
  onError,
}: {
  box: Box
  itemProduct: Product
  token: string
  onCancel: () => void
  onDone: () => void
  onError: (text: string) => void
}) {
  const catalog = useAsync(() => listProducts(itemProduct.product_type), [itemProduct.product_type])
  const [substituteId, setSubstituteId] = useState<number | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const inBox = new Set(box.items.map((item) => item.product.id))
  const options = catalog.data?.filter((product) => !inBox.has(product.id)) ?? []

  async function handleSwap(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const itemId = box.items.find((item) => item.product.id === itemProduct.id)?.id
    if (!substituteId || itemId === undefined) return
    setSubmitting(true)
    try {
      await swapItem(token, box.id, itemId, substituteId)
      onDone()
    } catch (error) {
      // A regra de 48 horas e de compatibilidade é decidida pelo servidor. A tela só mostra a resposta.
      onError(messageOf(error))
      setSubmitting(false)
    }
  }

  return (
    <form className="form" onSubmit={handleSwap} style={{ marginTop: 'var(--space-3)' }}>
      {catalog.loading && <p className="field__hint">Carregando substitutos…</p>}
      {catalog.error && <p className="field__error">{catalog.error}</p>}
      {!catalog.loading && !catalog.error && options.length === 0 && (
        <p className="field__hint">Não há outros produtos deste tipo disponíveis para trocar.</p>
      )}
      {options.length > 0 && (
        <label className="field">
          <span className="field__label">Novo produto (mesmo tipo)</span>
          <select value={substituteId ?? ''} onChange={(e) => setSubstituteId(Number(e.target.value) || null)}>
            <option value="">Escolha um produto</option>
            {options.map((product) => <option key={product.id} value={product.id}>{product.name}</option>)}
          </select>
        </label>
      )}
      <div className="form__row">
        <button type="submit" className="button button--small" disabled={!substituteId || submitting}>{submitting ? 'Trocando…' : 'Confirmar troca'}</button>
        <button type="button" className="button button--small button--ghost" onClick={onCancel}>Cancelar</button>
      </div>
    </form>
  )
}
