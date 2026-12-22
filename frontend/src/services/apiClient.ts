const API_PREFIX = '/api'

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// Status HTTP que o proxy devolve quando o servidor de origem está fora do ar.
const GATEWAY_ERROR_STATUSES = [502, 503, 504]

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  // Upload multipart: o navegador define o Content-Type com o limite (boundary).
  formData?: FormData
  token?: string | null
  signal?: AbortSignal
}

// Mensagem do backend (campo "detail") quando existe; senão, uma mensagem genérica.
async function readErrorMessage(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown }
    if (typeof data.detail === 'string') return data.detail
    if (Array.isArray(data.detail)) {
      // Erros de validação do FastAPI chegam como lista; mostramos a primeira mensagem.
      const first = data.detail[0] as { msg?: string } | undefined
      if (first?.msg) return traduzirValidacao(first.msg)
    }
  } catch {
    // Corpo que não é JSON: cai na mensagem genérica abaixo.
  }
  return `A API respondeu com erro (HTTP ${response.status}).`
}

function traduzirValidacao(msg: string): string {
  if (msg.includes('valid email')) return 'Informe um e-mail válido.'
  if (msg.includes('at least')) return 'Um dos campos está curto demais.'
  if (msg.includes('at most')) return 'Um dos campos está longo demais.'
  if (msg.includes('less than or equal')) return 'Um dos valores está acima do limite permitido.'
  if (msg.includes('greater than')) return 'Um dos valores está abaixo do limite permitido.'
  return 'Confira os dados informados.'
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'
  const payload = options.formData ?? (options.body === undefined ? undefined : JSON.stringify(options.body))
  if (options.token) headers.Authorization = `Bearer ${options.token}`

  let response: Response
  try {
    response = await fetch(`${API_PREFIX}${path}`, {
      method: options.method ?? 'GET',
      headers,
      body: payload,
      signal: options.signal,
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError('Não foi possível conectar à API. Verifique se o servidor está em execução.', 0)
  }

  if (GATEWAY_ERROR_STATUSES.includes(response.status)) {
    throw new ApiError('A API está indisponível no momento. Tente novamente em instantes.', response.status)
  }

  if (!response.ok) {
    throw new ApiError(await readErrorMessage(response), response.status)
  }

  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

// Atalho usado pelo health check (GET simples, sem token).
export function requestJson<T>(path: string): Promise<T> {
  return request<T>(path)
}
