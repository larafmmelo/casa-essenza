import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider } from '../context/AuthProvider'
import { LoginPage } from './AuthPages'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

function renderLogin() {
  return render(
    <MemoryRouter initialEntries={['/entrar']}>
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('tela de entrar', () => {
  it('não envia nada para a API quando os campos estão vazios ou inválidos', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch')
    renderLogin()

    fireEvent.change(screen.getByLabelText('E-mail'), { target: { value: 'nao-e-email' } })
    fireEvent.click(screen.getByRole('button', { name: 'Entrar' }))

    expect(await screen.findByText('Informe um e-mail válido, como nome@exemplo.com.')).toBeInTheDocument()
    expect(screen.getByText('Digite sua senha.')).toBeInTheDocument()
    expect(fetchSpy).not.toHaveBeenCalled()
  })

  it('mostra a mensagem da API quando as credenciais são recusadas', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ detail: 'E-mail ou senha incorretos.' }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' },
      }),
    )
    renderLogin()

    fireEvent.change(screen.getByLabelText('E-mail'), { target: { value: 'ana@example.com' } })
    fireEvent.change(screen.getByLabelText('Senha'), { target: { value: 'senha-errada' } })
    fireEvent.click(screen.getByRole('button', { name: 'Entrar' }))

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('E-mail ou senha incorretos.'))
  })
})
