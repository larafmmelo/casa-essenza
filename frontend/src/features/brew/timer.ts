// Lógica pura do cronômetro de extração. Não depende de React: assim pode ser testada sem interface.
import type { BrewStep } from '../../types/api'

export interface TimerState {
  // Tempo já acumulado em execuções anteriores (ms).
  accumulatedMs: number
  // Instante (Date.now) em que a execução atual começou; null quando pausado.
  startedAt: number | null
}

export const initialTimer: TimerState = { accumulatedMs: 0, startedAt: null }

export function isRunning(state: TimerState): boolean {
  return state.startedAt !== null
}

export function elapsedMs(state: TimerState, now: number): number {
  const current = state.startedAt === null ? 0 : Math.max(0, now - state.startedAt)
  return state.accumulatedMs + current
}

export function startTimer(state: TimerState, now: number): TimerState {
  if (isRunning(state)) return state
  return { ...state, startedAt: now }
}

export function pauseTimer(state: TimerState, now: number): TimerState {
  if (!isRunning(state)) return state
  return { accumulatedMs: elapsedMs(state, now), startedAt: null }
}

export function totalSeconds(steps: BrewStep[]): number {
  return steps.reduce((sum, step) => sum + step.seconds, 0)
}

export interface CurrentStep {
  index: number
  step: BrewStep
  startSeconds: number
  endSeconds: number
}

// Etapa em andamento para o tempo decorrido. Devolve null quando o preparo terminou.
export function currentStep(steps: BrewStep[], elapsedSeconds: number): CurrentStep | null {
  let start = 0
  for (let index = 0; index < steps.length; index += 1) {
    const step = steps[index]
    const end = start + step.seconds
    if (elapsedSeconds < end) {
      return { index, step, startSeconds: start, endSeconds: end }
    }
    start = end
  }
  return null
}

export function isFinished(steps: BrewStep[], elapsedSeconds: number): boolean {
  return steps.length > 0 && elapsedSeconds >= totalSeconds(steps)
}

// Formato mm:ss para o mostrador. Horas não aparecem: uma extração dura poucos minutos.
export function formatClock(seconds: number): string {
  const safe = Math.max(0, Math.floor(seconds))
  const minutes = Math.floor(safe / 60)
  const rest = safe % 60
  return `${String(minutes).padStart(2, '0')}:${String(rest).padStart(2, '0')}`
}
