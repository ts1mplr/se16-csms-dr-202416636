import { useEffect, useMemo } from 'react'
import { Link } from 'react-router-dom'
import L from 'leaflet'
import { MapContainer, Marker, Popup, TileLayer, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import type { Station } from '@/api/types'
import { stationState, type StationState } from '@/lib/station'

const COLORS: Record<StationState, string> = {
  available: '#16a34a',
  busy: '#f59e0b',
  offline: '#9ca3af',
}

function pin(state: StationState, selected: boolean) {
  return L.divIcon({
    className: '',
    html: `<div class="map-pin${selected ? ' selected' : ''}" style="background:${COLORS[state]}"></div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
    popupAnchor: [0, -14],
  })
}

function Viewport({ stations, selected }: { stations: Station[]; selected?: Station }) {
  const map = useMap()
  const key = stations.map((s) => s.station_id).join(',')

  useEffect(() => {
    if (!stations.length) return
    if (stations.length === 1) {
      map.setView([stations[0].latitude, stations[0].longitude], 15)
      return
    }
    map.fitBounds(L.latLngBounds(stations.map((s) => [s.latitude, s.longitude] as [number, number])), {
      padding: [40, 40],
      maxZoom: 15,
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, map])

  useEffect(() => {
    if (selected) map.flyTo([selected.latitude, selected.longitude], Math.max(map.getZoom(), 14))
  }, [selected, map])

  return null
}

interface Props {
  stations: Station[]
  selectedId?: number | null
  onSelect?: (id: number) => void
  height?: number | string
  link?: boolean
}

export function StationMap({ stations, selectedId, onSelect, height = '100%', link = true }: Props) {
  const selected = useMemo(() => stations.find((s) => s.station_id === selectedId), [stations, selectedId])

  return (
    <MapContainer center={[16.05, 107.5]} zoom={5} style={{ height, width: '100%' }} scrollWheelZoom>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Viewport stations={stations} selected={selected} />
      {stations.map((s) => (
        <Marker
          key={s.station_id}
          position={[s.latitude, s.longitude]}
          icon={pin(stationState(s), s.station_id === selectedId)}
          eventHandlers={{ click: () => onSelect?.(s.station_id) }}
        >
          <Popup>
            <strong>{s.station_name}</strong>
            <br />
            {s.location_name}
            {link && (
              <>
                <br />
                <Link to={`/stations/${s.station_id}`}>Xem chi tiết</Link>
              </>
            )}
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  )
}
