import { useState } from 'react'
import type { FormEvent } from 'react'
import { StateMessage } from '../components/StateMessage'
import { useAuth } from '../hooks/useAuth'
import { messageOf, useAsync } from '../hooks/useAsync'
import { formatDate, productTypeLabel } from '../lib/labels'
import { listBoxes, listSubscriptions } from '../services/subscriptionService'
import { createTastingEntry, listTastingEntries } from '../services/tastingService'
import type { Product } from '../types/api'

// Produtos que chegaram em caixas entregues. Só eles podem ser avaliados no diário.
async function loadDelivered(token: string): Promise<Product[]> {
  const subscriptions = await listSubscriptions(token)
  const boxes = await Promise.all(subscriptions.map((subscription) => listBoxes(token, subscription.id)))
  const products = new Map<number, Product>()
  boxes.flat().forEach((box) => {
    if (box.status !== 'ENTREGUE') return
    box.items.forEach((item) => products.set(item.product.id, item.product))
  })
  return [...products.values()]
}

export function TastingPage() {
  const { token } = useAuth()
  const entries = useAsync(() => (token ? listTastingEntries(token) : Promise.resolve([])), [token])
  const delivered = useAsync(() => (token ? loadDelivered(token) : Promise.resolve([])), [token])
  const [feedback, setFeedback] = useState<{ tone: 'ok' | 'error'; text: string } | null>(null)

  if (!token) return null

  return (
    <div className="page">
      <p className="eyebrow">Archive Log</p>
      <h1 className="page__title">Diário de degustação</h1>
      <p className="page__intro">Registre o que provou dos produtos que já chegaram na sua caixa. Cada registro guarda nota, notas sensoriais e contexto.</p>

      {delivered.loading && <StateMessage tone="loading" title="Verificando seus produtos recebidos…" />}
      {!delivered.loading && !delivered.error && delivered.data?.length === 0 && (
        <StateMessage tone="empty" title="Ainda não há produtos recebidos para avaliar.">
          Quando uma caixa for entregue, os produtos aparecem aqui para registro.
        </StateMessage>
      )}

      {delivered.data && delivered.data.length > 0 && (
        <TastingForm products={delivered.data} token={token} onSaved={(text) => { setFeedback({ tone: 'ok', text }); entries.reload() }} onError={(text) => setFeedback({ tone: 'error', text })} />
      )}

      {feedback && <p className={`feedback ${feedback.tone === 'error' ? 'feedback--error' : ''}`} role={feedback.tone === 'error' ? 'alert' : 'status'}>{feedback.text}</p>}

      <section className="section" aria-labelledby="registros">
        <h2 id="registros" className="section__title">Seus registros</h2>
        {entries.loading && <StateMessage tone="loading" title="Carregando registros…" />}
        {entries.error && <StateMessage tone="error" title="Não consegui carregar os registros." action={<button type="button" className="button button--small" onClick={entries.reload}>Tentar de novo</button>}>{entries.error}</StateMessage>}
        {!entries.loading && !entries.error && entries.data?.length === 0 && <StateMessage tone="empty" title="Nenhum registro ainda." />}
        {entries.data && entries.data.length > 0 && (
          <ul className="grid" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {entries.data.map((entry) => (
              <li key={entry.id}>
                <article className="card">
                  <span className="badge">{productTypeLabel[entry.product.product_type]}</span>
                  <h3 className="card__title">{entry.product.name}</h3>
                  <p className="stars" aria-label={`Nota ${entry.rating} de 5`}>{'★'.repeat(entry.rating)}{'☆'.repeat(5 - entry.rating)}</p>
                  {entry.sensory_notes && <p className="card__notes">{entry.sensory_notes}</p>}
                  <p className="card__meta">Registrado em {formatDate(entry.created_at)}</p>
                </article>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}

function TastingForm({
  products,
  token,
  onSaved,
  onError,
}: {
  products: Product[]
  token: string
  onSaved: (text: string) => void
  onError: (text: string) => void
}) {
  const [productId, setProductId] = useState<number>(products[0].id)
  const [rating, setRating] = useState(4)
  const [notes, setNotes] = useState('')
  const [occasion, setOccasion] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [notesError, setNotesError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (notes.length > 1000) {
      setNotesError('Use até 1000 caracteres nas notas.')
      return
    }
    setNotesError(null)
    setSubmitting(true)
    try {
      await createTastingEntry(token, { product_id: productId, rating, sensory_notes: notes.trim(), occasion: occasion.trim(), companion: '' })
      setNotes('')
      setOccasion('')
      onSaved('Degustação registrada.')
    } catch (error) {
      onError(messageOf(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} aria-labelledby="novo-registro">
      <h2 id="novo-registro" className="section__title">Novo registro</h2>
      <label className="field">
        <span className="field__label">Produto</span>
        <select value={productId} onChange={(e) => setProductId(Number(e.target.value))}>
          {products.map((product) => <option key={product.id} value={product.id}>{product.name}</option>)}
        </select>
      </label>
      <label className="field">
        <span className="field__label">Nota: {rating} de 5</span>
        <input type="range" min={1} max={5} step={1} value={rating} onChange={(e) => setRating(Number(e.target.value))} />
      </label>
      <label className="field">
        <span className="field__label">Notas sensoriais</span>
        <textarea value={notes} onChange={(e) => setNotes(e.target.value)} aria-invalid={Boolean(notesError)} maxLength={1200} />
        {notesError && <span className="field__error">{notesError}</span>}
      </label>
      <label className="field">
        <span className="field__label">Ocasião (opcional)</span>
        <input value={occasion} onChange={(e) => setOccasion(e.target.value)} maxLength={80} />
      </label>
      <div className="form__row">
        <button type="submit" className="button" disabled={submitting}>{submitting ? 'Salvando…' : 'Registrar degustação'}</button>
      </div>
    </form>
  )
}
