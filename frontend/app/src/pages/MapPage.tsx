import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ApiError, api, errorMessage } from '../api/client'
import type { Charger, MapPoint, SessionInfo, Station, StationDetail, StationRoute } from '../api/types'
import ChargerCard from '../components/ChargerCard'
import ReservationDialog from '../components/ReservationDialog'
import StationMap from '../components/StationMap'
import { useAuth } from '../context/AuthContext'
import { usePolling } from '../hooks/usePolling'
import type { StoredSession } from '../lib/activeSession'
import { formatDuration, formatTime, formatVnd } from '../lib/format'
import { formatRouteDistance, routeDisplaySteps } from '../lib/routeSteps'

interface Flash {
    kind: 'error' | 'success'
    text: string
}

export default function MapPage() {
    const { user, refresh } = useAuth()
    const navigate = useNavigate()

    const [stations, setStations] = useState<Station[]>([])
    const [coords, setCoords] = useState<GeolocationCoordinates | null>(null)
    const [query, setQuery] = useState('')
    const [selectedId, setSelectedId] = useState<number | null>(null)
    const [detail, setDetail] = useState<StationDetail | null>(null)
    const [flash, setFlash] = useState<Flash | null>(null)
    const [busyCharger, setBusyCharger] = useState<number | null>(null)
    const [reserveTarget, setReserveTarget] = useState<Charger | null>(null)
    const [active, setActive] = useState<StoredSession | null>(null)
    const [bill, setBill] = useState<SessionInfo | null>(null)
    const [now, setNow] = useState(() => Date.now())
    const [routeOrigin, setRouteOrigin] = useState<MapPoint | null>(null)
    const [pickingOrigin, setPickingOrigin] = useState(false)
    const [routeState, setRouteState] = useState<{key: string; route?: StationRoute; error?: string} | null>(null)
    const routeKey = selectedId !== null && routeOrigin ? selectedId + ':' + routeOrigin.join(',') : null
    const route = routeState?.key === routeKey ? routeState?.route : undefined
    const routeError = routeState?.key === routeKey ? routeState?.error : undefined
    const routeLoading = routeKey !== null && routeState?.key !== routeKey

    useEffect(() => {
        if (!routeKey || !routeOrigin || selectedId === null) return
        let cancelled = false
        const params = new URLSearchParams({lat: String(routeOrigin[0]), lon: String(routeOrigin[1])})
        api<StationRoute>(`/stations/${selectedId}/route?${params}`)
            .then(result => { if (!cancelled) setRouteState({key: routeKey, route: result}) })
            .catch(error => { if (!cancelled) setRouteState({key: routeKey, error: errorMessage(error)}) })
        return () => { cancelled = true }
    }, [routeKey, selectedId, routeOrigin])

    const locateForRoute = () => {
        setPickingOrigin(false)
        if (!navigator.geolocation) {
            setFlash({kind: 'error', text: 'Thiết bị không hỗ trợ định vị. Hãy chọn điểm xuất phát trên bản đồ.'})
            return
        }
        navigator.geolocation.getCurrentPosition(position => {
            setRouteState(null)
            setRouteOrigin([position.coords.latitude, position.coords.longitude])
        }, () => setFlash({kind: 'error', text: 'Không lấy được vị trí. Hãy chọn điểm xuất phát trên bản đồ.'}), {timeout: 10000})
    }

    useEffect(() => {
        const timer = window.setInterval(() => setNow(Date.now()), 1000)
        return () => window.clearInterval(timer)
    }, [])

    useEffect(() => {
        if (!flash) return
        const timer = window.setTimeout(() => setFlash(null), 6000)
        return () => window.clearTimeout(timer)
    }, [flash])

    const fetchStations = useCallback(async () => {
        try {
            let suffix = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : ''
            if (coords) suffix += (suffix ? '&' : '?') + 'lat=' + coords.latitude + '&lon=' + coords.longitude
            const data = await api<Station[]>(`/stations${suffix}`)
            setStations(data)
        } catch (error) {
            setFlash({ kind: 'error', text: errorMessage(error) })
        }
    }, [query, coords])

    useEffect(() => {
        if (!user) {
            setActive(null)
            setBill(null)
            return
        }
        let cancelled = false
        api<SessionInfo[]>('/sessions/me')
            .then((sessions) => {
                if (cancelled) return
                const current = sessions.find((s) => s.status === 'charging')
                if (current) {
                    const stored: StoredSession = {
                        id: current.id,
                        chargerId: current.charger_id,
                        stationId: current.station_id ?? undefined,
                        chargerCode: current.charger_code ?? '',
                        stationAddress: current.station_address ?? '',
                        startTime: current.start_time,
                        pricePerHour: current.price_per_hour ?? 0,
                    }
                    setActive(stored)
                }
            })
            .catch(() => undefined)
        return () => {
            cancelled = true
        }
    }, [user?.id])

    useEffect(() => {
        const timer = window.setTimeout(() => {
            void fetchStations()
        }, 250)
        return () => window.clearTimeout(timer)
    }, [fetchStations])

    usePolling(fetchStations, 10000)

    const fetchDetail = useCallback(async () => {
        if (selectedId === null) {
            setDetail(null)
            return
        }
        try {
            const data = await api<StationDetail>(`/stations/${selectedId}`)
            setDetail(data)

        } catch (error) {
            setFlash({ kind: 'error', text: errorMessage(error) })
        }
    }, [selectedId, refresh])

    usePolling(fetchDetail, 5000, selectedId !== null)

    const selectedStation = useMemo<Station | null>(() => {
        if (selectedId === null) return null
        return stations.find((station) => station.id === selectedId) ?? detail?.station ?? null
    }, [selectedId, stations, detail])

    const checkSession = useCallback(async () => {
        if (!active || !user) return
        try {
            const info = await api<SessionInfo>('/sessions/' + active.id)
            if (info.status === 'completed') {
                setBill(info)
                setActive(null)
                await refresh()
            }
        } catch (error) {
            setFlash({ kind: 'error', text: errorMessage(error) })
        }
    }, [active, user, refresh])
    usePolling(checkSession, 3000, Boolean(active && user))

    const activeElapsedSeconds = active
        ? (now - new Date(active.startTime).getTime()) / 1000
        : 0
    const activeEstimate = active
        ? Math.max(0, ((activeElapsedSeconds - (user?.bonus_seconds ?? 0)) / 3600) * active.pricePerHour)
        : 0

    const handleStart = async (charger: Charger) => {
        if (!user) return navigate("/login")
        if (active) {
            setFlash({
                kind: 'error',
                text: 'Bạn đang có phiên sạc chưa kết thúc. Hãy kết thúc phiên đó trước.',
            })
            return
        }
        setBusyCharger(charger.id)
        try {
            const session = await api<SessionInfo>('/sessions/start', {
                method: 'POST',
                body: { charger_id: charger.id },
            })
            const stored: StoredSession = {
                id: session.id,
                chargerId: session.charger_id,
                stationId: session.station_id ?? undefined,
                chargerCode: session.charger_code ?? charger.code,
                stationAddress: session.station_address ?? selectedStation?.address ?? '',
                startTime: session.start_time,
                pricePerHour: session.price_per_hour ?? selectedStation?.price_per_hour ?? 0,
            }
            setActive(stored)
            setFlash({ kind: 'success', text: 'Đã bắt đầu phiên sạc.' })
            await fetchDetail()
        } catch (error) {
            setFlash({ kind: 'error', text: errorMessage(error) })
            await fetchDetail()
        } finally {
            setBusyCharger(null)
        }
    }

    const handleStop = async () => {
        if (!active) return
        setBusyCharger(active.chargerId)
        try {
            const session = await api<SessionInfo>(`/sessions/${active.id}/stop`, {
                method: 'POST',
            })
            setActive(null)
            setBill(session)
            await refresh()
            await fetchDetail()
        } catch (error) {
            if (error instanceof ApiError && error.status === 409) {
                // Phiên đã bị hệ thống tự ngắt (UC05) — lấy hoá đơn và dọn trạng thái local.
                try {
                    const finished = await api<SessionInfo>(`/sessions/${active.id}`)
                    setActive(null)
                    setBill(finished)
                    await refresh()
                } catch {
                    setFlash({ kind: 'error', text: errorMessage(error) })
                }
            } else {
                setFlash({ kind: 'error', text: errorMessage(error) })
            }
        } finally {
            setBusyCharger(null)
        }
    }

    const handleReserve = (charger: Charger) => {
        if (!user) {
            navigate('/login')
            return
        }
        setReserveTarget(charger)
    }

    const isMine = (charger: Charger): boolean => {
        if (!active) return false
        return charger.active_session?.id === active.id
    }

    return (
        <div className="relative flex h-[calc(100vh-4rem)] flex-col lg:flex-row">
            <div className="relative h-64 flex-none lg:h-auto lg:flex-1">
                <StationMap
                    stations={stations}
                    selected={selectedStation}
                    onSelect={(station) => setSelectedId(station ? station.id : null)}
                    route={route}
                    origin={routeOrigin}
                    onPickOrigin={pickingOrigin ? (point) => {
                        setRouteOrigin(point)
                        setRouteState(null)
                        setPickingOrigin(false)
                    } : undefined}
                />

                {flash && (
                    <div
                        className={`absolute left-1/2 top-4 z-30 w-[min(92%,32rem)] -translate-x-1/2 rounded-xl px-4 py-3 text-sm shadow-lg ${flash.kind === 'error'
                                ? 'bg-rose-600 text-white'
                                : 'bg-emerald-600 text-white'
                            }`}
                    >
                        {flash.text}
                    </div>
                )}
            </div>

            <aside className="flex min-h-0 flex-1 flex-col border-t border-slate-200 bg-white lg:w-[440px] lg:flex-none lg:border-l lg:border-t-0">
                <div className="border-b border-slate-200 p-4">
                    <label className="block text-sm font-medium text-slate-600">
                        Tìm trạm sạc theo địa chỉ
                        <input
                            type="search"
                            value={query}
                            onChange={(event) => {
                                setQuery(event.target.value)
                                if (selectedId !== null) {
                                    setSelectedId(null)
                                }
                            }}
                            placeholder="Ví dụ: Hồ Tây, Times City..."
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
                        />
                    </label>
                    <button className="mt-2 text-sm text-sky-700" onClick={() => {
                        if (coords) return setCoords(null)
                        if (!navigator.geolocation) return window.alert('Trình duyệt không hỗ trợ định vị.')
                        navigator.geolocation.getCurrentPosition(p => {
                            setSelectedId(null)
                            setCoords(p.coords)
                        }, () => window.alert('Không xác định được vị trí. Hãy tìm theo địa chỉ.'))
                    }}>{coords ? 'Bỏ sắp xếp theo vị trí' : 'Tìm trạm gần tôi'}</button>

                    {active && (
                        <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3">
                            <div className="flex items-center justify-between">
                                <p className="text-sm font-semibold text-amber-800">
                                    ⚡ Đang sạc · Trụ {active.chargerCode}
                                </p>
                                <span className="rounded-md bg-white px-2 py-0.5 font-mono text-sm text-amber-700">
                                    {formatDuration(activeElapsedSeconds)}
                                </span>
                            </div>
                            <p className="mt-1 text-xs text-amber-700">
                                {active.stationAddress} · tạm tính {formatVnd(activeEstimate)}
                            </p>
                            <div className="mt-2 flex gap-2">
                                <button
                                    type="button"
                                    onClick={handleStop}
                                    disabled={busyCharger !== null}
                                    className="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
                                >
                                    Kết thúc phiên
                                </button>
                            </div>
                        </div>
                    )}
                </div>

                <div className="min-h-0 flex-1 overflow-y-auto p-4">
                    {selectedStation ? (
                        <div className="space-y-4">
                            <button
                                type="button"
                                onClick={() => setSelectedId(null)}
                                className="text-sm font-medium text-sky-600 hover:text-sky-700"
                            >
                                ← Danh sách trạm
                            </button>

                            <div>
                                <h2 className="text-lg font-semibold text-slate-800">
                                    {selectedStation.address}
                                </h2>
                                <p className="mt-1 text-sm text-slate-500">
                                    {formatVnd(selectedStation.price_per_hour)} / giờ · {selectedStation.charger_count} trụ
                                </p>
                            </div>

                            <section className="space-y-3 rounded-xl border border-sky-200 bg-sky-50 p-4">
                                <h3 className="font-semibold text-slate-900">Đường đi ngắn nhất đến trạm</h3>
                                <div className="flex flex-wrap gap-2">
                                    <button type="button" onClick={locateForRoute} className="rounded-lg bg-sky-700 px-3 py-2 text-sm text-white">Từ vị trí của tôi</button>
                                    <button type="button" onClick={() => setPickingOrigin(!pickingOrigin)} className="rounded-lg border border-sky-300 bg-white px-3 py-2 text-sm text-sky-800">{pickingOrigin ? 'Hủy chọn điểm' : 'Chọn điểm trên bản đồ'}</button>
                                    {routeOrigin && <button type="button" onClick={() => { setRouteOrigin(null); setRouteState(null); setPickingOrigin(false) }} className="text-sm text-slate-600 underline">Xóa lộ trình</button>}
                                </div>
                                {pickingOrigin && <p className="text-sm text-sky-800">Bấm vào một vị trí xuất phát trên bản đồ.</p>}
                                {routeLoading && <p role="status" className="text-sm text-slate-600">Đang tính đường đi A*…</p>}
                                {routeError && <p role="alert" className="text-sm text-rose-700">{routeError}</p>}
                                {route && <>
                                    <p className="text-2xl font-bold text-sky-900">{formatRouteDistance(route.distance_m)}</p>
                                    <p className="text-xs text-slate-600">Quãng đường tính theo tuyến ô tô màu xanh.</p>
                                    {route.distance_m === 0 && <p className="text-sm text-slate-600">Hai vị trí được ghép vào cùng điểm trên mạng đường.</p>}
                                    <ol className="max-h-48 list-decimal space-y-2 overflow-y-auto pl-5 text-sm text-slate-800">
                                        {routeDisplaySteps(route.steps, route.distance_m).map((step, index) => <li key={index}><span className="font-medium">{step.name}</span> · {formatRouteDistance(step.distance_m)}</li>)}
                                    </ol>
                                    <p className="text-xs text-slate-600">Dữ liệu © OpenStreetMap</p>
                                </>}
                            </section>

                            {detail ? (
                                <div className="space-y-3">
                                    {detail.chargers.map((charger) => (
                                        <ChargerCard
                                            key={charger.id}
                                            charger={charger}
                                            pricePerHour={detail.station.price_per_hour}
                                            isMine={isMine(charger)}
                                            busy={busyCharger === charger.id}
                                            isLoggedIn={Boolean(user)}
                                            onReserve={handleReserve}
                                            onStart={handleStart}
                                            onStop={handleStop}
                                        />
                                    ))}
                                    {detail.chargers.length === 0 && (
                                        <p className="text-sm text-slate-500">Trạm chưa có trụ sạc nào.</p>
                                    )}
                                </div>
                            ) : (
                                <p className="text-sm text-slate-500">Đang tải danh sách trụ...</p>
                            )}
                        </div>
                    ) : (
                        <div className="space-y-3">
                            <p className="text-sm text-slate-500">
                                {stations.length} trạm sạc · chọn trạm trên bản đồ hoặc trong danh sách
                            </p>
                            {stations.map((station) => (
                                <button
                                    key={station.id}
                                    type="button"
                                    onClick={() => setSelectedId(station.id)}
                                    className="w-full rounded-xl border border-slate-200 bg-white p-4 text-left shadow-sm transition hover:border-sky-300 hover:bg-sky-50/40"
                                >
                                    <p className="font-medium text-slate-800">{station.address}</p>
                                    <p className="mt-1 text-xs text-slate-500">
                                        {formatVnd(station.price_per_hour)} / giờ · {station.available_count}/
                                        {station.charger_count} trụ sẵn sàng
                                        {station.charging_count > 0 ? ` · ${station.charging_count} đang sạc` : ''}
                                    </p>
                                </button>
                            ))}
                            {stations.length === 0 && (
                                <p className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">
                                    Không tìm thấy trạm sạc phù hợp.
                                </p>
                            )}
                            {!user && (
                                <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-600">
                                    Bạn đang xem lịch trụ.{' '}
                                    <Link to="/login" className="font-medium text-sky-600">
                                        Đăng nhập
                                    </Link>{' '}
                                    để bắt đầu sạc hoặc đặt trước.
                                </p>
                            )}
                        </div>
                    )}
                </div>
            </aside>

            {reserveTarget && selectedStation && (
                <ReservationDialog
                    charger={reserveTarget}
                    station={selectedStation}
                    onClose={() => setReserveTarget(null)}
                    onCreated={() => {
                        setFlash({ kind: 'success', text: 'Đã đặt trước và trừ tiền cọc thành công.' })
                        void fetchDetail()
                    }}
                />
            )}

            {bill && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
                    <div className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-xl">
                        <h2 className="text-lg font-semibold">Hoá đơn phiên sạc</h2>
                        <dl className="mt-4 space-y-2 text-sm">
                            <div className="flex justify-between">
                                <dt className="text-slate-500">Trụ</dt>
                                <dd className="font-medium">{bill.charger_code ?? '—'}</dd>
                            </div>
                            <div className="flex justify-between">
                                <dt className="text-slate-500">Bắt đầu</dt>
                                <dd>{formatTime(bill.start_time)}</dd>
                            </div>
                            <div className="flex justify-between">
                                <dt className="text-slate-500">Kết thúc</dt>
                                <dd>{formatTime(bill.end_time)}</dd>
                            </div>
                            <div className="flex justify-between border-t border-slate-200 pt-2 text-base">
                                <dt className="font-medium text-slate-600">Tổng tiền</dt>
                                <dd className="font-bold text-slate-900">{formatVnd(bill.total_amount)} · Hoàn {formatVnd(bill.refund_amount)}<br />{bill.reason === "fault" ? "Sự cố · Miễn phí và bảo toàn thưởng" : "Thưởng đã dùng " + formatDuration(bill.used_bonus) + " · Nhận " + formatDuration(bill.earned_bonus)}</dd>
                            </div>
                        </dl>
                        <button
                            type="button"
                            onClick={() => setBill(null)}
                            className="mt-5 w-full rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold text-white hover:bg-sky-700"
                        >
                            Đóng
                        </button>
                    </div>
                </div>
            )}
        </div>
    )
}
