export interface StoredSession {
    id: number
    chargerId: number
    stationId?: number
    chargerCode: string
    stationAddress: string
    startTime: string
    pricePerHour: number
}
