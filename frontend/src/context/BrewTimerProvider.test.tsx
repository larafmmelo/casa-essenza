import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { useState } from 'react'
import { useBrewTimer } from '../hooks/useBrewTimer'
import { BrewTimerProvider } from './BrewTimerProvider'

function TimerPage() {
  const { start, running, elapsedSeconds } = useBrewTimer()
  return (
    <div>
      <button type="button" onClick={start}>iniciar</button>
      <p>{running ? 'rodando' : 'parado'}</p>
      <p data-testid="elapsed">{Math.floor(elapsedSeconds)}</p>
    </div>
  )
}

function OtherPage() {
  const { running, elapsedSeconds } = useBrewTimer()
  return (
    <div>
      <p>outra tela</p>
      <p>{running ? 'rodando' : 'parado'}</p>
      <p data-testid="elapsed-other">{Math.floor(elapsedSeconds)}</p>
    </div>
  )
}

// Simula a navegação: a tela que mostra o timer é trocada, mas o provedor continua montado.
function App() {
  const [page, setPage] = useState<'timer' | 'other'>('timer')
  return (
    <BrewTimerProvider>
      {page === 'timer' ? <TimerPage /> : <OtherPage />}
      <button type="button" onClick={() => setPage(page === 'timer' ? 'other' : 'timer')}>navegar</button>
    </BrewTimerProvider>
  )
}

afterEach(() => {
  cleanup()
})

describe('cronômetro entre telas', () => {
  it('continua contando depois que a tela que o iniciou é trocada', async () => {
    render(<App />)
    fireEvent.click(screen.getByText('iniciar'))

    fireEvent.click(screen.getByText('navegar'))
    expect(screen.getByText('outra tela')).toBeInTheDocument()

    await waitFor(
      () => expect(Number(screen.getByTestId('elapsed-other').textContent)).toBeGreaterThanOrEqual(1),
      { timeout: 3000 },
    )
    expect(screen.getByText('rodando')).toBeInTheDocument()
  })

  it('volta à tela com o mesmo tempo, sem reiniciar', async () => {
    render(<App />)
    fireEvent.click(screen.getByText('iniciar'))
    fireEvent.click(screen.getByText('navegar'))
    await act(() => new Promise((resolve) => setTimeout(resolve, 1200)))

    fireEvent.click(screen.getByText('navegar'))

    expect(Number(screen.getByTestId('elapsed').textContent)).toBeGreaterThanOrEqual(1)
  })
})
