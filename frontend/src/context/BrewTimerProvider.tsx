import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { elapsedMs, initialTimer, isFinished, isRunning, pauseTimer, startTimer } from '../features/brew/timer'
import type { TimerState } from '../features/brew/timer'
import { BrewTimerContext } from './brewTimerContext'
import type { BrewTimerValue } from './brewTimerContext'
import type { BrewRecipe } from '../types/api'

// O provedor fica acima das rotas. Por isso o cronômetro continua rodando ao navegar entre telas.
export function BrewTimerProvider({ children }: { children: ReactNode }) {
  const [productId, setProductId] = useState<number | null>(null)
  const [productName, setProductName] = useState<string | null>(null)
  const [recipe, setRecipe] = useState<BrewRecipe | null>(null)
  const [timer, setTimer] = useState<TimerState>(initialTimer)
  const [now, setNow] = useState(() => Date.now())

  const running = isRunning(timer)
  const elapsedSeconds = elapsedMs(timer, now) / 1000

  // Atualiza o mostrador só enquanto a contagem roda, para não gastar CPU à toa.
  useEffect(() => {
    if (!running) return undefined
    const id = window.setInterval(() => setNow(Date.now()), 250)
    return () => window.clearInterval(id)
  }, [running])

  // Preparo terminado: para sozinho no fim da última etapa.
  useEffect(() => {
    if (recipe && running && isFinished(recipe.steps, elapsedSeconds)) {
      setTimer((state) => pauseTimer(state, Date.now()))
    }
  }, [recipe, running, elapsedSeconds])

  const start = useCallback(() => {
    const current = Date.now()
    setNow(current)
    setTimer((state) => startTimer(state, current))
  }, [])

  const pause = useCallback(() => {
    const current = Date.now()
    setNow(current)
    setTimer((state) => pauseTimer(state, current))
  }, [])

  const reset = useCallback(() => setTimer(initialTimer), [])

  const load = useCallback(
    (nextProductId: number, nextName: string, nextRecipe: BrewRecipe) => {
      // Trocar de café reinicia o cronômetro. Abrir o mesmo café de novo mantém a contagem.
      setProductId((previous) => {
        if (previous !== nextProductId) setTimer(initialTimer)
        return nextProductId
      })
      setProductName(nextName)
      setRecipe(nextRecipe)
    },
    [],
  )

  const value = useMemo<BrewTimerValue>(
    () => ({ productId, productName, recipe, running, elapsedSeconds, start, pause, reset, load }),
    [productId, productName, recipe, running, elapsedSeconds, start, pause, reset, load],
  )

  return <BrewTimerContext.Provider value={value}>{children}</BrewTimerContext.Provider>
}
