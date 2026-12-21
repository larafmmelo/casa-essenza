import { useState } from 'react'
import type { FormEvent } from 'react'
import { StateMessage } from '../components/StateMessage'
import { messageOf } from '../hooks/useAsync'
import { dishOptions, flavorOptions, occasionOptions, timeOptions } from '../lib/labels'
import { fetchPairing } from '../services/pairingService'
import type { PairingResponse, PairingSuggestion } from '../types/api'

export function PairingPage() {
  const [occasion, setOccasion] = useState(occasionOptions[0].value)
  const [dish, setDish] = useState(dishOptions[0].value)
  const [timeOfDay, setTimeOfDay] = useState(timeOptions[0].value)
  const [flavor, setFlavor] = useState(flavorOptions[1].value)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<PairingResponse | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError(null)
    try {
      setResult(await fetchPairing({ occasion, dish, time_of_day: timeOfDay, flavor }))
    } catch (caught) {
      setResult(null)
      setError(messageOf(caught))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <p className="eyebrow">Pairing Studio</p>
      <h1 className="page__title">Harmonize um vinho e um café com o seu momento</h1>
      <p className="page__intro">As sugestões seguem regras documentadas, não um modelo de IA. Cada resultado mostra as justificativas usadas.</p>

      <form className="form" onSubmit={handleSubmit}>
        <div className="two-col">
          <Select id="ocasiao" label="Ocasião" value={occasion} onChange={setOccasion} options={occasionOptions} />
          <Select id="prato" label="Prato" value={dish} onChange={setDish} options={dishOptions} />
          <Select id="momento" label="Momento do dia" value={timeOfDay} onChange={setTimeOfDay} options={timeOptions} />
          <Select id="sabor" label="Preferência de sabor" value={flavor} onChange={setFlavor} options={flavorOptions} />
        </div>
        <div className="form__row">
          <button type="submit" className="button" disabled={loading}>{loading ? 'Harmonizando…' : 'Sugerir harmonização'}</button>
        </div>
      </form>

      {error && <StateMessage tone="error" title="Não consegui gerar a harmonização.">{error}</StateMessage>}
      {result && !result.wine && !result.coffee && <StateMessage tone="empty" title="Não há produtos ativos para esta combinação." />}
      {result && (
        <div className="two-col" aria-live="polite">
          <SuggestionCard title="Vinho" suggestion={result.wine} />
          <SuggestionCard title="Café" suggestion={result.coffee} />
        </div>
      )}
    </div>
  )
}

function Select({
  id,
  label,
  value,
  onChange,
  options,
}: {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  options: { value: string; label: string }[]
}) {
  return (
    <label className="field" htmlFor={id}>
      <span className="field__label">{label}</span>
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
    </label>
  )
}

function SuggestionCard({ title, suggestion }: { title: string; suggestion: PairingSuggestion | null }) {
  if (!suggestion) {
    return <StateMessage tone="empty" title={`Sem ${title.toLowerCase()} disponível`} />
  }
  return (
    <article className="card" aria-label={`Sugestão de ${title.toLowerCase()}`}>
      <span className="badge">{title}</span>
      <h2 className="card__title">{suggestion.product.name}</h2>
      <p className="card__meta">Compatibilidade: {suggestion.match_percent}%</p>
      <ul className="justify">
        {suggestion.justification.map((line) => <li key={line}>{line}</li>)}
      </ul>
      {suggestion.product.harmonization_suggestion && <p className="card__notes">Harmonização cadastrada: {suggestion.product.harmonization_suggestion}</p>}
    </article>
  )
}
