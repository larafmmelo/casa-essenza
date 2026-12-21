const API_PREFIX = '/api'

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// Status HTTP que o proxy (Vite em dev ou um reverse proxy em produção) devolve
// quando o servidor de origem está fora do ar.
const GATEWAY_ERROR_STATUSES = [502, 503, 504]

// Ponto único de tratamento de falhas de rede e de respostas HTTP com erro.
// Status 0 indica que a requisição nem chegou a obter resposta.
export async function requestJson<T>(path: string): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_PREFIX}${path}`, {
      headers: { Accept: 'application/json' },
    })
  } catch {
    throw new ApiError('Não foi possível conectar à API. Verifique se o servidor está em execução.', 0)
  }

  if (GATEWAY_ERROR_STATUSES.includes(response.status)) {
    throw new ApiError('A API está indisponível no momento. Tente novamente em instantes.', response.status)
  }

  if (!response.ok) {
    throw new ApiError(`A API respondeu com erro (HTTP ${response.status}).`, response.status)
  }

  return (await response.json()) as T
}
