import { useState } from 'react'
import { Link } from 'react-router-dom'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { api } from '@/api'
import type { Station } from '@/api/types'
import { Empty, ErrorBox, Loading } from '@/components/ui'
import { StationMap } from '@/components/StationMap'
import { availableCount, minPrice, stationState } from '@/lib/station'
import { formatMoney } from '@/lib/format'
import { useDebounced } from '@/lib/useDebounced'

interface Coords {
  lat: number
  lng: number
}

function StationItem({ station, selected, onSelect }: { station: Station; selected: boolean; onSelect: () => void }) {
  const state = stationState(station)
  const price = minPrice(station)
  return (
    <div className={`station-item${selected ? ' selected' : ''}`} onClick={onSelect}>
      <div className="row between">
        <strong>{station.station_name}</strong>
        <span className={`status-dot status-${state}`} />
      </div>
      <div className="muted small">{station.location_name}</div>
      <div className="row between small">
        <span>
          {availableCount(station)}/{station.connectors.length} súng trống
          {station.distance_km != null && ` · ${station.distance_km.toFixed(1)} km`}
        </span>
        <span>{price != null ? `từ ${formatMoney(price)}/kWh` : ''}</span>
      </div>
      <Link to={`/stations/${station.station_id}`} className="small" onClick={(e) => e.stopPropagation()}>
        Chi tiết &amp; sạc →
      </Link>
    </div>
  )
}

export function StationsPage() {
  const [q, setQ] = useState('')
  const [availableOnly, setAvailableOnly] = useState(false)
  const [coords, setCoords] = useState<Coords | null>(null)
  const [geoError, setGeoError] = useState<string | null>(null)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const search = useDebounced(q.trim(), 300)

  const stations = useQuery({
    queryKey: ['stations', search, availableOnly, coords],
    queryFn: () =>
      api.stations.list({
        q: search || undefined,
        available_only: availableOnly || undefined,
        lat: coords?.lat,
        lng: coords?.lng,
      }),
    placeholderData: keepPreviousData,
    refetchInterval: 10_000,
  })

  function locate() {
    setGeoError(null)
    if (!navigator.geolocation) {
      setGeoError('Trình duyệt không hỗ trợ định vị')
      return
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => setCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
      () => setGeoError('Không lấy được vị trí của bạn'),
    )
  }

  const data = stations.data ?? []

  return (
    <div className="stations-layout">
      <aside className="stations-side">
        <div className="filters">
          <input
            type="search"
            placeholder="Tìm theo tên trạm hoặc địa chỉ…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <div className="row between">
            <label className="check">
              <input type="checkbox" checked={availableOnly} onChange={(e) => setAvailableOnly(e.target.checked)} />
              Chỉ trạm còn súng trống
            </label>
            {coords ? (
              <button className="btn btn-ghost small" onClick={() => setCoords(null)}>
                Bỏ định vị
              </button>
            ) : (
              <button className="btn btn-ghost small" onClick={locate}>
                📍 Gần tôi
              </button>
            )}
          </div>
          {geoError && <div className="alert alert-error">{geoError}</div>}
        </div>

        <div className="station-list">
          {stations.isPending && <Loading />}
          {stations.isError && <ErrorBox error={stations.error} />}
          {stations.isSuccess && data.length === 0 && <Empty>Không tìm thấy trạm sạc nào.</Empty>}
          {data.map((s) => (
            <StationItem
              key={s.station_id}
              station={s}
              selected={s.station_id === selectedId}
              onSelect={() => setSelectedId(s.station_id)}
            />
          ))}
        </div>
      </aside>
      <section className="stations-map">
        <StationMap stations={data} selectedId={selectedId} onSelect={setSelectedId} />
      </section>
    </div>
  )
}
