import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, request } from './apiClient'

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('cliente da API', () => {
  it('mostra a mensagem de detalhe que o backend devolve', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(409, { detail: 'Só é possível trocar até 48 horas.' }))

    const error = await request('/boxes/1/items/2/swap', { method: 'POST' }).catch((caught: unknown) => caught)

    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).status).toBe(409)
    expect((error as ApiError).message).toBe('Só é possível trocar até 48 horas.')
  })

  it('traduz erros de validação do FastAPI para uma frase compreensível', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(422, { detail: [{ msg: 'value is not a valid email address' }] }),
    )

    const error = await request('/auth/register', { method: 'POST', body: {} }).catch((caught: unknown) => caught)

    expect((error as ApiError).message).toBe('Informe um e-mail válido.')
  })

  it('informa indisponibilidade quando o servidor cai atrás do proxy', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(null, { status: 503 }))

    const error = await request('/products').catch((caught: unknown) => caught)

    expect((error as ApiError).status).toBe(503)
    expect((error as ApiError).message).toContain('indisponível')
  })

  it('informa falha de conexão quando a requisição nem chega', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))

    const error = await request('/products').catch((caught: unknown) => caught)

    expect((error as ApiError).status).toBe(0)
  })

  it('envia o token no cabeçalho Authorization quando informado', async () => {
    const spy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(200, { ok: true }))

    await request('/auth/me', { token: 'abc.def.ghi' })

    const init = spy.mock.calls[0][1] as RequestInit
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer abc.def.ghi')
  })
})
