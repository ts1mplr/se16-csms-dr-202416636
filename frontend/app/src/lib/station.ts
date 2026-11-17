import type { Station } from '@/api/types'

export type StationState = 'available' | 'busy' | 'offline'

export function stationState(s: Station): StationState {
  if (s.connectors.some((c) => c.status === 'Available')) return 'available'
  if (s.connectors.some((c) => c.status === 'Charging')) return 'busy'
  return 'offline'
}

export function availableCount(s: Station): number {
  return s.connectors.filter((c) => c.status === 'Available').length
}

export function minPrice(s: Station): number | null {
  return s.connectors.length ? Math.min(...s.connectors.map((c) => c.price_per_kwh)) : null
}
