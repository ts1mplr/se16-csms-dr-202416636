import { useEffect } from 'react'
import L from 'leaflet'
import { MapContainer, Marker, Popup, TileLayer, useMap, useMapEvents } from 'react-leaflet'
import type { Station } from '../api/types'
import { formatVnd } from '../lib/format'

function buildIcon(active: boolean): L.DivIcon {
    const background = active ? '#0284c7' : '#059669'
    return L.divIcon({
        className: '',
        html: `<div style="display:flex;align-items:center;justify-content:center;width:34px;height:34px;border-radius:9999px;background:${background};color:#fff;font-size:17px;border:2px solid #fff;box-shadow:0 3px 10px rgba(15,23,42,.35)">⚡</div>`,
        iconSize: [34, 34],
        iconAnchor: [17, 17],
        popupAnchor: [0, -18],
    })
}

const DEFAULT_ICON = buildIcon(false)
const SELECTED_ICON = buildIcon(true)

function FlyToStation({ station }: { station: Station | null }) {
    const map = useMap()
    const id = station?.id
    const lat = station?.lat
    const lon = station?.lon

    useEffect(() => {
        if (id !== undefined && lat !== undefined && lon !== undefined) {
            map.stop()
            map.setView([lat, lon] as [number, number], Math.max(map.getZoom(), 15), {
                animate: false,
            })
        }
    }, [map, id, lat, lon])

    return null
}

function MapClickHandler({ onDeselect }: { onDeselect: () => void }) {
    useMapEvents({
        click: () => onDeselect(),
    })
    return null
}

interface Props {
    stations: Station[]
    selected: Station | null
    onSelect: (station: Station | null) => void
}

export default function StationMap({ stations, selected, onSelect }: Props) {
    return (
        <MapContainer
            center={[21.0285, 105.8542] as [number, number]}
            zoom={13}
            className="h-full w-full"
            scrollWheelZoom
        >
            <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            <FlyToStation station={selected} />
            <MapClickHandler onDeselect={() => onSelect(null)} />
            {stations.map((station) => (
                <Marker
                    key={station.id}
                    position={[station.lat, station.lon] as [number, number]}
                    icon={selected?.id === station.id ? SELECTED_ICON : DEFAULT_ICON}
                    eventHandlers={{ click: () => onSelect(station) }}
                >
                    <Popup>
                        <div className="min-w-[180px] space-y-1">
                            <p className="text-sm font-semibold text-slate-800">{station.address}</p>
                            <p className="text-xs text-slate-600">{formatVnd(station.price_per_hour)} / giờ</p>
                            <p className="text-xs text-slate-500">
                                {station.charger_count} trụ · {station.available_count} sẵn sàng
                            </p>
                        </div>
                    </Popup>
                </Marker>
            ))}
        </MapContainer>
    )
}
