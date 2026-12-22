// Token guardado no navegador. Acesso protegido por try/catch: alguns navegadores bloqueiam o storage.
const TOKEN_KEY = 'casa-essenza.token'

export function readToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function saveToken(token: string): void {
  try {
    window.localStorage.setItem(TOKEN_KEY, token)
  } catch {
    // Sem storage, a sessão dura só enquanto a página estiver aberta.
  }
}

export function clearToken(): void {
  try {
    window.localStorage.removeItem(TOKEN_KEY)
  } catch {
    // Nada a limpar se o storage não existe.
  }
}
