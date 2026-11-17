export type ConnectorStatus = 'Available' | 'Charging' | 'Maintenance'

export interface User {
  user_id: number
  username: string
  balance: number
  is_admin: boolean
}

export interface Connector {
  connector_id: number
  station_id: number
  status: ConnectorStatus
  price_per_kwh: number
}

export interface Station {
  station_id: number
  station_name: string
  location_name: string
  latitude: number
  longitude: number
  connectors: Connector[]
  distance_km: number | null
}

export interface Transaction {
  transaction_id: number
  user_id: number
  username: string
  connector_id: number
  station_id: number
  station_name: string
  price_per_kwh: number
  start_time: string
  end_time: string | null
  energy_consumed: number | null
  total_cost: number | null
}

export interface ActiveTransaction extends Transaction {
  estimated_energy: number
  estimated_cost: number
  server_time: string | null
}

export interface AdminStats {
  total_users: number
  total_stations: number
  connectors_by_status: Record<ConnectorStatus, number>
  total_transactions: number
  active_transactions: number
  total_energy_kwh: number
  total_revenue: number
}

export interface Token {
  access_token: string
  token_type: string
  expires_in: number
}

export interface StationInput {
  station_name: string
  location_name: string
  latitude: number
  longitude: number
}

export interface StationFilters {
  q?: string
  lat?: number
  lng?: number
  radius_km?: number
  available_only?: boolean
}
