import { request } from './client'
import type {
  ActiveTransaction,
  AdminStats,
  Connector,
  ConnectorStatus,
  Station,
  StationFilters,
  StationInput,
  Token,
  Transaction,
  User,
} from './types'

export const api = {
  auth: {
    register: (username: string, password: string) =>
      request<User>('/auth/register', { method: 'POST', body: { username, password }, auth: false }),
    login: (username: string, password: string) =>
      request<Token>('/auth/login', { method: 'POST', form: { username, password }, auth: false }),
    logout: () => request<void>('/auth/logout', { method: 'POST' }),
  },

  users: {
    me: () => request<User>('/users/me'),
    topup: (amount: number) => request<User>('/users/me/topup', { method: 'POST', body: { amount } }),
    list: () => request<User[]>('/users', { params: { limit: 500 } }),
    topupUser: (id: number, amount: number) =>
      request<User>(`/users/${id}/topup`, { method: 'POST', body: { amount } }),
    setAdmin: (id: number, is_admin: boolean) =>
      request<User>(`/users/${id}`, { method: 'PATCH', body: { is_admin } }),
  },

  stations: {
    list: (filters: StationFilters = {}) =>
      request<Station[]>('/stations', { params: { ...filters }, auth: false }),
    get: (id: number) => request<Station>(`/stations/${id}`, { auth: false }),
    create: (data: StationInput & { connectors: { price_per_kwh: number }[] }) =>
      request<Station>('/stations', { method: 'POST', body: data }),
    update: (id: number, data: Partial<StationInput>) =>
      request<Station>(`/stations/${id}`, { method: 'PATCH', body: data }),
    remove: (id: number) => request<void>(`/stations/${id}`, { method: 'DELETE' }),
    addConnector: (stationId: number, data: { price_per_kwh: number; status: ConnectorStatus }) =>
      request<Connector>(`/stations/${stationId}/connectors`, { method: 'POST', body: data }),
  },

  connectors: {
    update: (id: number, data: { price_per_kwh?: number; status?: ConnectorStatus }) =>
      request<Connector>(`/connectors/${id}`, { method: 'PATCH', body: data }),
    remove: (id: number) => request<void>(`/connectors/${id}`, { method: 'DELETE' }),
  },

  transactions: {
    start: (connector_id: number) =>
      request<Transaction>('/transactions/start', { method: 'POST', body: { connector_id } }),
    stop: (id: number) => request<Transaction>(`/transactions/${id}/stop`, { method: 'POST' }),
    mine: () => request<Transaction[]>('/transactions/me', { params: { limit: 200 } }),
    active: () => request<ActiveTransaction | null>('/transactions/me/active'),
    list: (params: { active?: boolean; user_id?: number } = {}) =>
      request<Transaction[]>('/transactions', { params: { ...params, limit: 500 } }),
  },

  admin: {
    stats: () => request<AdminStats>('/admin/stats'),
  },
}
