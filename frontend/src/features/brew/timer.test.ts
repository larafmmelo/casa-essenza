import { describe, expect, it } from 'vitest'
import type { BrewStep } from '../../types/api'
import {
  currentStep,
  elapsedMs,
  formatClock,
  initialTimer,
  isFinished,
  pauseTimer,
  startTimer,
  totalSeconds,
} from './timer'

const V60: BrewStep[] = [
  { name: 'Pré-infusão', seconds: 30, water_ml: 40 },
  { name: 'Primeira despejada', seconds: 45, water_ml: 110 },
  { name: 'Despejada final', seconds: 60, water_ml: 100 },
]

describe('cronômetro', () => {
  it('acumula tempo entre iniciar e pausar, sem depender de quem renderiza', () => {
    const running = startTimer(initialTimer, 1_000)
    const paused = pauseTimer(running, 4_000)

    expect(elapsedMs(paused, 9_999)).toBe(3_000)
    expect(paused.startedAt).toBeNull()
  })

  it('retoma a contagem sem perder o tempo anterior', () => {
    const first = pauseTimer(startTimer(initialTimer, 0), 5_000)
    const resumed = startTimer(first, 10_000)

    expect(elapsedMs(resumed, 12_000)).toBe(7_000)
  })

  it('ignora iniciar duas vezes e pausar quando já está pausado', () => {
    const running = startTimer(initialTimer, 100)

    expect(startTimer(running, 500)).toBe(running)
    expect(pauseTimer(initialTimer, 500)).toBe(initialTimer)
  })
})

describe('etapas do preparo', () => {
  it('soma o tempo total da receita', () => {
    expect(totalSeconds(V60)).toBe(135)
  })

  it('identifica a etapa em andamento pelo tempo decorrido', () => {
    expect(currentStep(V60, 0)?.step.name).toBe('Pré-infusão')
    expect(currentStep(V60, 30)?.step.name).toBe('Primeira despejada')
    expect(currentStep(V60, 80)?.step.name).toBe('Despejada final')
  })

  it('informa início e fim da etapa atual', () => {
    const step = currentStep(V60, 40)

    expect(step?.startSeconds).toBe(30)
    expect(step?.endSeconds).toBe(75)
  })

  it('termina quando o tempo total passa, sem etapa atual', () => {
    expect(currentStep(V60, 135)).toBeNull()
    expect(isFinished(V60, 134)).toBe(false)
    expect(isFinished(V60, 135)).toBe(true)
  })

  it('não considera finalizada uma receita sem etapas', () => {
    expect(isFinished([], 100)).toBe(false)
  })
})

describe('formatação', () => {
  it('mostra minutos e segundos com dois dígitos', () => {
    expect(formatClock(0)).toBe('00:00')
    expect(formatClock(75.9)).toBe('01:15')
    expect(formatClock(-3)).toBe('00:00')
  })
})
