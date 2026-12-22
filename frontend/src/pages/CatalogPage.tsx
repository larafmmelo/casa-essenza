import { useState } from 'react'
import { Link } from 'react-router-dom'
import { StateMessage } from '../components/StateMessage'
import { useAsync } from '../hooks/useAsync'
import { listProducts } from '../services/catalogService'
import type { ProductType } from '../types/api'
import { productTypeLabel } from '../lib/labels'

type Filter = 'ALL' | ProductType

const FILTERS: { value: Filter; label: string }[] = [
  { value: 'ALL', label: 'Todos' },
  { value: 'WINE', label: 'Vinhos' },
  { value: 'COFFEE', label: 'Cafés' },
]

export function CatalogPage() {
  const [filter, setFilter] = useState<Filter>('ALL')
  const products = useAsync(() => listProducts(filter === 'ALL' ? undefined : filter), [filter])

  return (
    <div className="page">
      <p className="eyebrow">Catálogo</p>
      <h1 className="page__title">Vinhos e cafés da curadoria</h1>
      <p className="page__intro">Cada ficha traz notas de prova, preparo e uma sugestão de harmonização. Os produtos são fictícios.</p>

      <div className="filters" role="group" aria-label="Filtrar por tipo">
        {FILTERS.map((item) => (
          <button key={item.value} type="button" className="chip" aria-pressed={filter === item.value} onClick={() => setFilter(item.value)}>
            {item.label}
          </button>
        ))}
      </div>

      {products.loading && <StateMessage tone="loading" title="Carregando o catálogo…" />}
      {products.error && (
        <StateMessage tone="error" title="Não consegui carregar o catálogo." action={<button type="button" className="button button--small" onClick={products.reload}>Tentar de novo</button>}>
          {products.error}
        </StateMessage>
      )}
      {!products.loading && !products.error && products.data?.length === 0 && (
        <StateMessage tone="empty" title="Nenhum produto neste filtro ainda." />
      )}

      {!products.loading && !products.error && products.data && products.data.length > 0 && (
        <ul className="grid" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
          {products.data.map((product) => (
            <li key={product.id}>
              <article className="card">
                <span className="badge">{productTypeLabel[product.product_type]}</span>
                <h2 className="card__title">{product.name}</h2>
                <p className="card__meta">{product.producer.name} · {product.region.name}, {product.region.country}</p>
                <p className="card__notes">Notas: {product.tasting_notes.join(', ')}.</p>
                {product.harmonization_suggestion && <p className="card__notes">Harmonização: {product.harmonization_suggestion}</p>}
                {product.product_type === 'COFFEE' && (
                  <Link className="button button--small button--ghost" to={`/cafes/${product.id}/preparo`}>Preparar com timer</Link>
                )}
              </article>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
