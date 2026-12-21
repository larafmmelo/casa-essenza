import { createContext } from 'react'
import type { BrewRecipe } from '../types/api'

export interface BrewTimerValue {
  productId: number | null
  productName: string | null
  recipe: BrewRecipe | null
  running: boolean
  elapsedSeconds: number
  start: () => void
  pause: () => void
  reset: () => void
  load: (productId: number, productName: string, recipe: BrewRecipe) => void
}

export const BrewTimerContext = createContext<BrewTimerValue | null>(null)
