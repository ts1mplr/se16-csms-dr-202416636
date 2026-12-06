export interface User {
    id: number
    username: string
    is_admin: boolean
    balance: number
}

export interface AuthResponse {
    access_token: string
    token_type: string
    user: User
}

export type ChargerStatus = 'available' | 'charging' | 'offline'

export interface Station {
    id: number
    address: string
    lat: number
    lon: number
    price_per_hour: number
    charger_count: number
    available_count: number
    charging_count: number
}

export interface ReservationBrief {
    id: number
    start_time: string
    end_time: string
}

export interface ActiveSessionBrief {
    id: number
    start_time: string
    is_guest: boolean
}

export interface Charger {
    id: number
    code: string
    status: ChargerStatus
    is_charging: boolean
    reserved_now: boolean
    next_reservation: ReservationBrief | null
    reservations?: ReservationBrief[]
    active_session: ActiveSessionBrief | null
}

export interface StationDetail {
    station: Station
    chargers: Charger[]
}

export interface Reservation {
    id: number
    user_id: number
    charger_id: number
    start_time: string
    end_time: string
    deposit_amount: number
    refund_amount: number
    status: 'booked' | 'closed'
    charger_code: string | null
    station_address: string | null
}

export interface SessionInfo {
    id: number
    user_id: number | null
    charger_id: number
    start_time: string
    end_time: string | null
    total_amount: number
    status: 'charging' | 'completed'
    station_id: number | null
    charger_code: string | null
    station_address: string | null
    price_per_hour: number | null
    guest_token?: string | null
}

export interface Payment {
    id: number
    session_id: number
    user_id: number | null
    amount: number
    paid_at: string | null
    charger_code: string | null
    station_address: string | null
    username?: string | null
}

export interface Overview {
    total_stations: number
    total_chargers: number
    chargers_available: number
    chargers_charging: number
    chargers_offline: number
    active_sessions: number
    booked_reservations: number
    completed_sessions: number
    total_revenue: number
    total_refunded: number
}

export interface ChargerStatusResult {
    charger: Charger
    stopped_sessions: number
    refunded_reservations: number
}
