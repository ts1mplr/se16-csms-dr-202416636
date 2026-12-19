import { useEffect } from 'react'
import L from 'leaflet'
import { CircleMarker, MapContainer, Marker, Polyline, Popup, TileLayer, useMap, useMapEvents } from 'react-leaflet'
import type { MapPoint, Station, StationRoute } from '../api/types'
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

function MapClickHandler({ onClick }: { onClick: (point: MapPoint) => void }) {
    useMapEvents({
        click: (event) => onClick([event.latlng.lat, event.latlng.lng]),
    })
    return null
}

function RouteOverlay({ route }: { route: StationRoute }) {
    const map = useMap()
    useEffect(() => {
        map.fitBounds(L.latLngBounds([route.origin, ...route.coordinates, route.destination]), {padding: [35, 35], maxZoom: 17})
    }, [map, route])
    return <>
        <Polyline positions={route.coordinates} pathOptions={{color: '#0757d5', weight: 6, opacity: .9}} />
        <Polyline positions={[route.origin, route.coordinates[0]]} pathOptions={{color: '#64748b', dashArray: '7 7', weight: 3}} />
        <Polyline positions={[route.coordinates[route.coordinates.length - 1], route.destination]} pathOptions={{color: '#64748b', dashArray: '7 7', weight: 3}} />
        <CircleMarker center={route.origin} radius={8} pathOptions={{color: 'white', fillColor: '#0757d5', fillOpacity: 1}}>
            <Popup>Vị trí xuất phát thực tế</Popup>
        </CircleMarker>
        {route.origin_access_m > 1 && <CircleMarker center={route.coordinates[0]} radius={7} pathOptions={{color: 'white', fillColor: '#0d9488', fillOpacity: 1}}>
            <Popup>Điểm lên đường ô tô</Popup>
        </CircleMarker>}
        {route.destination_access_m > 1 && <CircleMarker center={route.coordinates[route.coordinates.length - 1]} radius={7} pathOptions={{color: 'white', fillColor: '#0d9488', fillOpacity: 1}}>
            <Popup>Điểm xuống đường ô tô</Popup>
        </CircleMarker>}
    </>
}

interface Props {
    stations: Station[]
    selected: Station | null
    onSelect: (station: Station | null) => void
    route?: StationRoute | null
    origin?: MapPoint | null
    onPickOrigin?: (point: MapPoint) => void
}

export default function StationMap({ stations, selected, onSelect, route, origin, onPickOrigin }: Props) {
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
            <MapClickHandler onClick={(point) => onPickOrigin ? onPickOrigin(point) : route ? undefined : onSelect(null)} />
            {route && <RouteOverlay route={route} />}
            {!route && origin && <CircleMarker center={origin} radius={8} pathOptions={{color: 'white', fillColor: '#0757d5', fillOpacity: 1}}><Popup>Điểm xuất phát</Popup></CircleMarker>}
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
