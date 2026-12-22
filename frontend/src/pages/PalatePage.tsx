import { useState } from 'react'
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer } from 'recharts'
import { StateMessage } from '../components/StateMessage'
import { useAuth } from '../hooks/useAuth'
import { messageOf, useAsync } from '../hooks/useAsync'
import { fetchMatches, fetchPalateProfile, savePalateProfile } from '../services/palateService'
import type { PalateDimension, PalateProfile, ProductMatch } from '../types/api'

const DIMENSIONS: { key: PalateDimension; label: string; hint: string }[] = [
  { key: 'acidity', label: 'Acidez', hint: 'Frescor e vivacidade.' },
  { key: 'body', label: 'Corpo', hint: 'Peso na boca.' },
  { key: 'sweetness', label: 'Doçura', hint: 'Sensação doce percebida.' },
  { key: 'intensity', label: 'Intensidade', hint: 'Torra ou taninos.' },
  { key: 'complexity', label: 'Complexidade', hint: 'Variedade de notas.' },
]

const DEFAULT_VALUES: Record<PalateDimension, number> = {
  acidity: 50,
  body: 50,
  sweetness: 50,
  intensity: 50,
  complexity: 50,
}

export function PalatePage() {
  const { token } = useAuth()
  const profile = useAsync(() => (token ? fetchPalateProfile(token) : Promise.resolve(null)), [token])

  return (
    <div className="page">
      <p className="eyebrow">Perfil sensorial</p>
      <h1 className="page__title">Como você sente o vinho e o café</h1>
      <p className="page__intro">
        Ajuste os cinco eixos. O gráfico muda enquanto você mexe, e a compatibilidade com o catálogo é calculada pelo servidor ao salvar.
      </p>

      {profile.loading && <StateMessage tone="loading" title="Carregando seu perfil…" />}
      {profile.error && (
        <StateMessage tone="error" title="Não consegui carregar seu perfil." action={<button type="button" className="button button--small" onClick={profile.reload}>Tentar de novo</button>}>
          {profile.error}
        </StateMessage>
      )}
      {!profile.loading && !profile.error && token && (
        <PalateEditor key={profile.data?.updated_at ?? 'novo'} initial={profile.data} token={token} />
      )}
    </div>
  )
}

function PalateEditor({ initial, token }: { initial: PalateProfile | null; token: string }) {
  const [values, setValues] = useState<Record<PalateDimension, number>>(() =>
    initial ? { acidity: initial.acidity, body: initial.body, sweetness: initial.sweetness, intensity: initial.intensity, complexity: initial.complexity } : DEFAULT_VALUES,
  )
  const [saving, setSaving] = useState(false)
  const [feedback, setFeedback] = useState<{ tone: 'ok' | 'error'; text: string } | null>(null)
  const [matches, setMatches] = useState<ProductMatch[] | null>(null)

  const radarData = DIMENSIONS.map((dimension) => ({ dimension: dimension.label, valor: values[dimension.key] }))

  function update(key: PalateDimension, value: number) {
    setValues((current) => ({ ...current, [key]: value }))
  }

  async function handleSave() {
    setSaving(true)
    setFeedback(null)
    try {
      await savePalateProfile(token, values)
      const ranked = await fetchMatches(token)
      setMatches(ranked.slice(0, 5))
      setFeedback({ tone: 'ok', text: 'Perfil salvo. Veja abaixo os produtos mais compatíveis.' })
    } catch (error) {
      setFeedback({ tone: 'error', text: messageOf(error) })
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="two-col">
      <div className="section" style={{ borderTop: 0, paddingTop: 0 }}>
        {DIMENSIONS.map((dimension) => (
          <label key={dimension.key} className="field">
            <span className="field__label">{dimension.label}: {values[dimension.key]}</span>
            <input
              type="range"
              min={0}
              max={100}
              step={1}
              value={values[dimension.key]}
              onChange={(event) => update(dimension.key, Number(event.target.value))}
              aria-describedby={`hint-${dimension.key}`}
            />
            <span id={`hint-${dimension.key}`} className="field__hint">{dimension.hint}</span>
          </label>
        ))}
        <div className="form__row">
          <button type="button" className="button" onClick={handleSave} disabled={saving}>
            {saving ? 'Salvando…' : 'Salvar perfil'}
          </button>
        </div>
        {feedback && <p className={`feedback ${feedback.tone === 'error' ? 'feedback--error' : ''}`} role={feedback.tone === 'error' ? 'alert' : 'status'}>{feedback.text}</p>}
      </div>

      <div>
        <div className="chart-box" aria-label="Gráfico radar do perfil sensorial">
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart data={radarData} outerRadius="75%">
              <PolarGrid stroke="#c9ced6" />
              <PolarAngleAxis dataKey="dimension" tick={{ fill: '#2a1d19', fontSize: 12 }} />
              <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
              <Radar name="Seu perfil" dataKey="valor" stroke="#5e1f2e" fill="#5e1f2e" fillOpacity={0.25} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
        {matches && matches.length > 0 && (
          <ol className="section" style={{ paddingLeft: '1.2rem' }}>
            {matches.map((match) => (
              <li key={match.product.id}>{match.product.name} · {match.match_percent}% de compatibilidade</li>
            ))}
          </ol>
        )}
      </div>
    </div>
  )
}
