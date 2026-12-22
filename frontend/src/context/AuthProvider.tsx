import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError } from '../services/apiClient'
import { fetchMe, login as loginRequest, register as registerRequest } from '../services/authService'
import { clearToken, readToken, saveToken } from '../services/session'
import type { CurrentUser } from '../types/api'
import { AuthContext } from './authContext'
import type { AuthStatus, AuthValue } from './authContext'

interface Session {
  status: AuthStatus
  token: string | null
  user: CurrentUser | null
}

// Estado global só para a sessão, que é compartilhada por todas as telas.
export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session>(() => {
    const stored = readToken()
    return { status: stored ? 'loading' : 'anonymous', token: null, user: null }
  })

  // Ao abrir a página, valida o token guardado. Roda uma vez, na montagem.
  useEffect(() => {
    const stored = readToken()
    if (!stored) return undefined
    let active = true
    fetchMe(stored)
      .then((me) => {
        if (active) setSession({ status: 'authenticated', token: stored, user: me })
      })
      .catch((error: unknown) => {
        if (!active) return
        // Token recusado pela API é descartado. Falha de rede mantém o token guardado para tentar depois.
        if (error instanceof ApiError && error.status === 401) clearToken()
        setSession({ status: 'anonymous', token: null, user: null })
      })
    return () => {
      active = false
    }
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const { access_token } = await loginRequest(email, password)
    const me = await fetchMe(access_token)
    saveToken(access_token)
    setSession({ status: 'authenticated', token: access_token, user: me })
  }, [])

  const signUp = useCallback(
    async (fullName: string, email: string, password: string) => {
      await registerRequest(fullName, email, password)
      await login(email, password)
    },
    [login],
  )

  const logout = useCallback(() => {
    clearToken()
    setSession({ status: 'anonymous', token: null, user: null })
  }, [])

  const value = useMemo<AuthValue>(
    () => ({ status: session.status, user: session.user, token: session.token, login, signUp, logout }),
    [session, login, signUp, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
