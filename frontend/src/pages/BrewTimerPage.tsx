import { useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { StateMessage } from '../components/StateMessage'
import { useBrewTimer } from '../hooks/useBrewTimer'
import { currentStep, formatClock, isFinished, totalSeconds } from '../features/brew/timer'
import { messageOf, useAsync } from '../hooks/useAsync'
import { getProduct } from '../services/catalogService'
import { fetchBrewRecipe } from '../services/experienceService'
import { Pause, Play, RotateCcw } from 'lucide-react'

export function BrewTimerPage() {
  const { productId: rawId } = useParams()
  const productId = Number(rawId)
  const { load, productId: activeId, running, elapsedSeconds, start, pause, reset } = useBrewTimer()

  const data = useAsync(async () => {
    const [product, recipe] = await Promise.all([getProduct(productId), fetchBrewRecipe(productId)])
    return { product, recipe }
  }, [productId])

  // Quando a receita chega, ela vai para o contexto. Assim o cronômetro segue rodando ao sair da tela.
  useEffect(() => {
    if (data.data?.recipe) load(productId, data.data.product.name, data.data.recipe)
  }, [data.data, productId, load])

  if (data.loading) return <StateMessage tone="loading" title="Carregando a receita…" />
  if (data.error) return <StateMessage tone="error" title="Não consegui carregar a receita." action={<button type="button" className="button button--small" onClick={data.reload}>Tentar de novo</button>}>{messageOf(data.error)}</StateMessage>
  if (!data.data) return null
  if (!data.data.recipe) {
    return <StateMessage tone="empty" title="Este café ainda não tem receita de extração cadastrada." />
  }

  const { product, recipe } = data.data
  const isActive = activeId === productId
  const elapsed = isActive ? elapsedSeconds : 0
  const step = currentStep(recipe.steps, elapsed)
  const done = isFinished(recipe.steps, elapsed)
  const total = totalSeconds(recipe.steps)

  return (
    <div className="page">
      <p className="eyebrow">Brew Timer · {recipe.method}</p>
      <h1 className="page__title">{product.name}</h1>
      <p className="page__intro">
        {recipe.coffee_grams} g de café para {recipe.water_ml} ml de água. O cronômetro continua rodando se você navegar para outra tela.
      </p>

      <div className="two-col">
        <section className="timer" aria-labelledby="cronometro">
          <h2 id="cronometro" className="section__title">Cronômetro</h2>
          <p className="timer__clock" role="timer" aria-live="off" aria-label={`Tempo decorrido ${formatClock(elapsed)}`}>{formatClock(elapsed)}</p>
          <p className="card__meta">
            {done ? 'Preparo concluído.' : step ? `Etapa atual: ${step.step.name}` : 'Pronto para começar.'}
            {' · '}Total: {formatClock(total)}
          </p>
          <div className="form__row">
            {running ? (
              <button type="button" className="button" onClick={pause} aria-label="Pausar cronômetro"><Pause size={16} aria-hidden="true" /> Pausar</button>
            ) : (
              <button type="button" className="button" onClick={start} disabled={done} aria-label="Iniciar cronômetro"><Play size={16} aria-hidden="true" /> {isActive && elapsed > 0 ? 'Continuar' : 'Iniciar'}</button>
            )}
            <button type="button" className="button button--ghost" onClick={reset} disabled={!isActive || elapsed === 0} aria-label="Reiniciar cronômetro"><RotateCcw size={16} aria-hidden="true" /> Reiniciar</button>
          </div>
        </section>

        <section className="section" style={{ borderTop: 0, paddingTop: 0 }} aria-labelledby="etapas">
          <h2 id="etapas" className="section__title">Etapas</h2>
          <ol className="steps">
            {recipe.steps.map((item, index) => (
              <li key={item.name} aria-current={step?.index === index ? 'step' : undefined}>
                <strong>{item.name}</strong> · {item.seconds} s · {item.water_ml} ml de água
              </li>
            ))}
          </ol>
        </section>
      </div>
    </div>
  )
}
