import { useContext } from 'react'
import { AuthContext } from '../context/authContext'
import type { AuthValue } from '../context/authContext'

export function useAuth(): AuthValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth precisa estar dentro de AuthProvider.')
  return value
}
