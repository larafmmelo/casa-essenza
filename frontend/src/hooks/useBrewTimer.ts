import { useContext } from 'react'
import { BrewTimerContext } from '../context/brewTimerContext'
import type { BrewTimerValue } from '../context/brewTimerContext'

export function useBrewTimer(): BrewTimerValue {
  const value = useContext(BrewTimerContext)
  if (!value) throw new Error('useBrewTimer precisa estar dentro de BrewTimerProvider.')
  return value
}
