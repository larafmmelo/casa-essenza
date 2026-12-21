import { useState } from 'react'
import type { FormEvent } from 'react'
import { StateMessage } from '../components/StateMessage'
import { useAuth } from '../hooks/useAuth'
import { messageOf } from '../hooks/useAsync'
import { askSommelier } from '../services/sommelierService'
import type { SommelierAnswer } from '../types/api'

const EXAMPLES = [
  'Quero um vinho leve para risoto de limão siciliano.',
  'Qual café tem doçura elevada?',
  'Quais produtos combinam com meu perfil?',
]

export function SommelierPage() {
  const { token } = useAuth()
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [answer, setAnswer] = useState<SommelierAnswer | null>(null)
  const [lengthError, setLengthError] = useState<string | null>(null)

  async function ask(text: string) {
    if (!token) return
    setLengthError(null)
    if (text.trim().length < 3) {
      setLengthError('Escreva uma pergunta com pelo menos 3 caracteres.')
      return
    }
    setLoading(true)
    setError(null)
    try {
      setAnswer(await askSommelier(token, text.trim()))
    } catch (caught) {
      setAnswer(null)
      setError(messageOf(caught))
    } finally {
      setLoading(false)
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void ask(question)
  }

  return (
    <div className="page">
      <p className="eyebrow">Sommelier</p>
      <h1 className="page__title">Pergunte sobre as fichas do catálogo</h1>
      <p className="page__intro">
        As respostas usam só o que está cadastrado nas fichas. Quando faltar informação, o Sommelier diz isso.
      </p>

      <form className="form" onSubmit={handleSubmit}>
        <label className="field">
          <span className="field__label">Sua pergunta</span>
          <textarea value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={500} aria-invalid={Boolean(lengthError)} />
          {lengthError && <span className="field__error">{lengthError}</span>}
        </label>
        <div className="filters" role="group" aria-label="Exemplos de perguntas">
          {EXAMPLES.map((example) => (
            <button key={example} type="button" className="chip" onClick={() => setQuestion(example)}>{example}</button>
          ))}
        </div>
        <div className="form__row">
          <button type="submit" className="button" disabled={loading}>{loading ? 'Consultando as fichas…' : 'Perguntar'}</button>
        </div>
      </form>

      {error && <StateMessage tone="error" title="O Sommelier não respondeu agora.">{error}</StateMessage>}

      {answer && (
        <section className="section" aria-live="polite" aria-labelledby="resposta">
          <h2 id="resposta" className="section__title">Resposta</h2>
          <p className="badge">Modo demonstrativo · sem modelo de linguagem</p>
          {answer.insufficient_data ? (
            <StateMessage tone="empty" title="Dados insuficientes no catálogo.">{answer.answer}</StateMessage>
          ) : (
            <div className="card" style={{ maxWidth: '48rem' }}>
              <p style={{ whiteSpace: 'pre-line', margin: 0 }}>{answer.answer}</p>
            </div>
          )}
          {answer.unsupported_criteria.length > 0 && (
            <p className="field__hint">Critérios que o catálogo não registra: {answer.unsupported_criteria.join(', ')}.</p>
          )}
        </section>
      )}
    </div>
  )
}
