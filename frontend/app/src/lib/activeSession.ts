export interface StoredSession {
    id: number
    chargerId: number
    stationId?: number
    chargerCode: string
    stationAddress: string
    startTime: string
    pricePerHour: number
    isGuest: boolean
    guestToken?: string
}

const KEY = 'csms_active_session'

export function loadActiveSession(): StoredSession | null {
    const raw = window.localStorage.getItem(KEY)
    if (!raw) return null
    try {
        const parsed = JSON.parse(raw) as StoredSession
        if (typeof parsed.id !== 'number' || typeof parsed.chargerId !== 'number') {
            return null
        }
        return parsed
    } catch {
        return null
    }
}

export function saveActiveSession(session: StoredSession | null): void {
    if (session) {
        window.localStorage.setItem(KEY, JSON.stringify(session))
    } else {
        window.localStorage.removeItem(KEY)
    }
}
