const TOKEN_KEY = 'csms_token'

export class ApiError extends Error {
    status: number

    constructor(status: number, message: string) {
        super(message)
        this.name = 'ApiError'
        this.status = status
    }
}

export function getToken(): string | null {
    return window.localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null): void {
    if (token) {
        window.localStorage.setItem(TOKEN_KEY, token)
    } else {
        window.localStorage.removeItem(TOKEN_KEY)
    }
}

export function clearToken(): void {
    window.localStorage.removeItem(TOKEN_KEY)
}

interface RequestOptions {
    method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
    body?: unknown
    guestToken?: string | null
}

function safeJson(text: string): unknown {
    try {
        return JSON.parse(text)
    } catch {
        return null
    }
}

function extractMessage(payload: unknown): string | null {
    if (!payload || typeof payload !== 'object') return null
    const detail = (payload as { detail?: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
        const parts = detail.map((item) => {
            if (item && typeof item === 'object' && 'msg' in item) {
                return String((item as { msg: unknown }).msg)
            }
            return String(item)
        })
        return parts.filter(Boolean).join('; ')
    }
    return null
}

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const headers: Record<string, string> = {}
    if (options.body !== undefined) {
        headers['Content-Type'] = 'application/json'
    }
    const token = getToken()
    if (token) {
        headers.Authorization = `Bearer ${token}`
    }
    if (options.guestToken) {
        headers['X-Guest-Token'] = options.guestToken
    }

    const response = await fetch(`/api${path}`, {
        method: options.method ?? 'GET',
        headers,
        body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    })

    if (response.status === 204) {
        return undefined as T
    }

    const text = await response.text()
    const data = text ? safeJson(text) : null

    if (!response.ok) {
        throw new ApiError(response.status, extractMessage(data) ?? `Lỗi ${response.status}`)
    }

    return data as T
}

export function errorMessage(error: unknown): string {
    if (error instanceof Error) return error.message
    return 'Đã xảy ra lỗi không xác định.'
}
