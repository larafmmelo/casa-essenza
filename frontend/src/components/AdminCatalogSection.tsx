import { useState } from 'react'
import type { FormEvent } from 'react'
import { messageOf, useAsync } from '../hooks/useAsync'
import { createProduct, createProducer, createRegion, deactivateProduct, listProducers, listProducts, listRegions } from '../services/catalogService'
import type { ProductInput } from '../services/catalogService'
import type { ProductType } from '../types/api'
import { productTypeLabel } from '../lib/labels'
import { StateMessage } from './StateMessage'

type Feedback = { tone: 'ok' | 'error'; text: string } | null

const SCORE_FIELDS = [
  { key: 'acidity', label: 'Acidez' },
  { key: 'body', label: 'Corpo' },
  { key: 'sweetness', label: 'Doçura' },
  { key: 'intensity', label: 'Intensidade' },
  { key: 'complexity', label: 'Complexidade' },
] as const

// Cadastro e desativação de produtos. Edição completa fica para uma etapa futura.
export function AdminCatalogSection({ token }: { token: string }) {
  const products = useAsync(() => listProducts(), [])
  const producers = useAsync(() => listProducers(), [])
  const regions = useAsync(() => listRegions(), [])
  const [feedback, setFeedback] = useState<Feedback>(null)

  async function handleDeactivate(productId: number, name: string) {
    try {
      await deactivateProduct(token, productId)
      setFeedback({ tone: 'ok', text: `${name} foi desativado e saiu do catálogo.` })
      products.reload()
    } catch (error) {
      setFeedback({ tone: 'error', text: messageOf(error) })
    }
  }

  return (
    <section className="section" aria-labelledby="gestao-catalogo">
      <h2 id="gestao-catalogo" className="section__title">Catálogo</h2>
      {feedback && <p className={`feedback ${feedback.tone === 'error' ? 'feedback--error' : ''}`} role={feedback.tone === 'error' ? 'alert' : 'status'}>{feedback.text}</p>}

      {products.loading && <StateMessage tone="loading" title="Carregando produtos…" />}
      {products.error && <StateMessage tone="error" title="Não consegui carregar os produtos.">{products.error}</StateMessage>}
      {products.data && products.data.length === 0 && <StateMessage tone="empty" title="Nenhum produto ativo no catálogo." />}
      {products.data && products.data.length > 0 && (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th scope="col">Produto</th><th scope="col">Tipo</th><th scope="col">Região</th><th scope="col">Ação</th></tr></thead>
            <tbody>
              {products.data.map((product) => (
                <tr key={product.id}>
                  <td>{product.name}</td>
                  <td>{productTypeLabel[product.product_type]}</td>
                  <td>{product.region.name}</td>
                  <td>
                    <button type="button" className="button button--small button--ghost" onClick={() => handleDeactivate(product.id, product.name)}>
                      Desativar
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="two-col">
        <QuickAddProducer token={token} onDone={(text) => { setFeedback({ tone: 'ok', text }); producers.reload() }} onError={(text) => setFeedback({ tone: 'error', text })} />
        <QuickAddRegion token={token} onDone={(text) => { setFeedback({ tone: 'ok', text }); regions.reload() }} onError={(text) => setFeedback({ tone: 'error', text })} />
      </div>

      {producers.data && regions.data && producers.data.length > 0 && regions.data.length > 0 ? (
        <NewProductForm
          token={token}
          producerIds={producers.data.map((p) => ({ id: p.id, name: p.name }))}
          regionIds={regions.data.map((r) => ({ id: r.id, name: `${r.name} (${r.country})` }))}
          onCreated={(name) => { setFeedback({ tone: 'ok', text: `${name} cadastrado.` }); products.reload() }}
          onError={(text) => setFeedback({ tone: 'error', text })}
        />
      ) : (
        <StateMessage tone="empty" title="Cadastre ao menos um produtor e uma região para criar produtos." />
      )}
    </section>
  )
}

function QuickAddProducer({ token, onDone, onError }: { token: string; onDone: (text: string) => void; onError: (text: string) => void }) {
  const [name, setName] = useState('')
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (name.trim().length < 2) return onError('Informe o nome do produtor.')
    try {
      await createProducer(token, name.trim())
      setName('')
      onDone(`Produtor ${name.trim()} cadastrado.`)
    } catch (error) {
      onError(messageOf(error))
    }
  }
  return (
    <form className="form" onSubmit={handleSubmit}>
      <label className="field">
        <span className="field__label">Novo produtor</span>
        <input value={name} onChange={(e) => setName(e.target.value)} maxLength={120} />
      </label>
      <div className="form__row"><button type="submit" className="button button--small">Cadastrar produtor</button></div>
    </form>
  )
}

function QuickAddRegion({ token, onDone, onError }: { token: string; onDone: (text: string) => void; onError: (text: string) => void }) {
  const [name, setName] = useState('')
  const [country, setCountry] = useState('')
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (name.trim().length < 2 || country.trim().length < 2) return onError('Informe o nome da região e o país.')
    try {
      await createRegion(token, name.trim(), country.trim())
      setName('')
      setCountry('')
      onDone(`Região ${name.trim()} cadastrada.`)
    } catch (error) {
      onError(messageOf(error))
    }
  }
  return (
    <form className="form" onSubmit={handleSubmit}>
      <label className="field">
        <span className="field__label">Nova região</span>
        <input value={name} onChange={(e) => setName(e.target.value)} maxLength={120} />
      </label>
      <label className="field">
        <span className="field__label">País</span>
        <input value={country} onChange={(e) => setCountry(e.target.value)} maxLength={80} />
      </label>
      <div className="form__row"><button type="submit" className="button button--small">Cadastrar região</button></div>
    </form>
  )
}

function NewProductForm({
  token,
  producerIds,
  regionIds,
  onCreated,
  onError,
}: {
  token: string
  producerIds: { id: number; name: string }[]
  regionIds: { id: number; name: string }[]
  onCreated: (name: string) => void
  onError: (text: string) => void
}) {
  const [productType, setProductType] = useState<ProductType>('WINE')
  const [name, setName] = useState('')
  const [producerId, setProducerId] = useState(producerIds[0].id)
  const [regionId, setRegionId] = useState(regionIds[0].id)
  const [originCountry, setOriginCountry] = useState('')
  const [lot, setLot] = useState('')
  const [notes, setNotes] = useState('')
  const [preparation, setPreparation] = useState('')
  const [harmonization, setHarmonization] = useState('')
  const [scores, setScores] = useState<Record<(typeof SCORE_FIELDS)[number]['key'], number>>({
    acidity: 50, body: 50, sweetness: 50, intensity: 50, complexity: 50,
  })
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const tastingNotes = notes.split(',').map((note) => note.trim()).filter(Boolean)
    if (name.trim().length < 2) return onError('Informe o nome do produto.')
    if (tastingNotes.length === 0) return onError('Informe ao menos uma nota de prova, separada por vírgula.')
    if (preparation.trim().length < 3) return onError('Descreva o preparo do produto.')

    const input: ProductInput = {
      product_type: productType,
      name: name.trim(),
      producer_id: producerId,
      region_id: regionId,
      origin_country: originCountry.trim(),
      lot_or_vintage: lot.trim(),
      tasting_notes: tastingNotes,
      preparation: preparation.trim(),
      harmonization_suggestion: harmonization.trim(),
      ...scores,
    }
    setSubmitting(true)
    try {
      await createProduct(token, input)
      setName('')
      setNotes('')
      onCreated(input.name)
    } catch (error) {
      // A validação completa (faixas, tamanhos e duplicidade de nome) é feita pelo servidor.
      onError(messageOf(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} aria-labelledby="novo-produto">
      <h3 id="novo-produto" className="section__title" style={{ fontSize: '1.1rem' }}>Novo produto</h3>
      <label className="field"><span className="field__label">Tipo</span>
        <select value={productType} onChange={(e) => setProductType(e.target.value as ProductType)}>
          <option value="WINE">Vinho</option>
          <option value="COFFEE">Café</option>
        </select>
      </label>
      <label className="field"><span className="field__label">Nome</span><input value={name} onChange={(e) => setName(e.target.value)} maxLength={160} /></label>
      <label className="field"><span className="field__label">Produtor</span>
        <select value={producerId} onChange={(e) => setProducerId(Number(e.target.value))}>
          {producerIds.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </label>
      <label className="field"><span className="field__label">Região</span>
        <select value={regionId} onChange={(e) => setRegionId(Number(e.target.value))}>
          {regionIds.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
        </select>
      </label>
      <label className="field"><span className="field__label">País de origem</span><input value={originCountry} onChange={(e) => setOriginCountry(e.target.value)} maxLength={80} /></label>
      <label className="field"><span className="field__label">Lote ou safra</span><input value={lot} onChange={(e) => setLot(e.target.value)} maxLength={40} /></label>
      <label className="field"><span className="field__label">Notas de prova (separadas por vírgula)</span><input value={notes} onChange={(e) => setNotes(e.target.value)} /></label>
      <label className="field"><span className="field__label">Preparo</span><input value={preparation} onChange={(e) => setPreparation(e.target.value)} maxLength={200} /></label>
      <label className="field"><span className="field__label">Harmonização (opcional)</span><input value={harmonization} onChange={(e) => setHarmonization(e.target.value)} maxLength={200} /></label>
      {SCORE_FIELDS.map((field) => (
        <label key={field.key} className="field">
          <span className="field__label">{field.label}: {scores[field.key]}</span>
          <input type="range" min={0} max={100} value={scores[field.key]} onChange={(e) => setScores((current) => ({ ...current, [field.key]: Number(e.target.value) }))} />
        </label>
      ))}
      <div className="form__row"><button type="submit" className="button" disabled={submitting}>{submitting ? 'Cadastrando…' : 'Cadastrar produto'}</button></div>
    </form>
  )
}
