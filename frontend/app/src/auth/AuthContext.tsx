import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/api'
import { setUnauthorizedHandler, tokenStore } from '@/api/client'
import type { User } from '@/api/types'

interface AuthState {
  user: User | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  register: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient()
  const [token, setToken] = useState<string | null>(() => tokenStore.get())

  const me = useQuery({
    queryKey: ['me'],
    queryFn: api.users.me,
    enabled: !!token,
    retry: false,
  })

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setToken(null)
      qc.clear()
    })
    return () => setUnauthorizedHandler(null)
  }, [qc])

  const login = useCallback(
    async (username: string, password: string) => {
      const res = await api.auth.login(username, password)
      tokenStore.set(res.access_token)
      qc.clear()
      setToken(res.access_token)
    },
    [qc],
  )

  const register = useCallback(
    async (username: string, password: string) => {
      await api.auth.register(username, password)
      await login(username, password)
    },
    [login],
  )

  const logout = useCallback(async () => {
    try {
      await api.auth.logout()
    } catch {
      // token có thể đã hết hạn — vẫn đăng xuất phía client
    }
    tokenStore.clear()
    setToken(null)
    qc.clear()
  }, [qc])

  const value = useMemo<AuthState>(
    () => ({
      user: token ? (me.data ?? null) : null,
      loading: !!token && me.isPending,
      login,
      register,
      logout,
    }),
    [token, me.data, me.isPending, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth phải nằm trong AuthProvider')
  return ctx
}
