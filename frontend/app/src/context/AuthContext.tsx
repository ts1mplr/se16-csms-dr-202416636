import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError, api, clearToken, getToken, setToken } from '../api/client'
import type { AuthResponse, User } from '../api/types'

interface AuthContextValue {
    user: User | null
    loading: boolean
    login: (username: string, password: string) => Promise<void>
    register: (username: string, password: string) => Promise<void>
    logout: () => void
    refresh: () => Promise<void>
    topUp: (amount: number) => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null)
    const [loading, setLoading] = useState<boolean>(() => Boolean(getToken()))

    const refresh = useCallback(async () => {
        if (!getToken()) {
            setUser(null)
            setLoading(false)
            return
        }
        const token = getToken()
        try {
            const me = await api<User>('/auth/me')
            if (getToken() === token) setUser(me)
        } catch (error) {
            if (getToken() === token && error instanceof ApiError && error.status === 401) {
                clearToken()
                setUser(null)
            }
        } finally {
            setLoading(false)
        }
    }, [])

    useEffect(() => {
        void refresh()
    }, [refresh])

    const login = useCallback(async (username: string, password: string) => {
        const response = await api<AuthResponse>('/auth/login', {
            method: 'POST',
            body: { username, password },
        })
        setToken(response.access_token)
        setUser(response.user)
    }, [])

    const register = useCallback(async (username: string, password: string) => {
        const response = await api<AuthResponse>('/auth/register', {
            method: 'POST',
            body: { username, password },
        })
        setToken(response.access_token)
        setUser(response.user)
    }, [])

    const logout = useCallback(() => {
        clearToken()
        setUser(null)
    }, [])

    const topUp = useCallback(async (amount: number) => {
        const updated = await api<{ url: string }>('/wallet/topup', {
            method: 'POST',
            body: { amount },
        })
        window.location.assign(updated.url)
    }, [])

    const value = useMemo<AuthContextValue>(
        () => ({ user, loading, login, register, logout, refresh, topUp }),
        [user, loading, login, register, logout, refresh, topUp],
    )

    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
    const context = useContext(AuthContext)
    if (!context) {
        throw new Error('useAuth phải được dùng bên trong AuthProvider')
    }
    return context
}
