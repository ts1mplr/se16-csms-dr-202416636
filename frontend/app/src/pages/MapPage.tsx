import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { ApiError, api, errorMessage, getToken } from '../api/client'
import type { Charger, MapPoint, SessionInfo, Station, StationDetail, StationRoute } from '../api/types'
import ChargerCard from '../components/ChargerCard'
import ReservationDialog from '../components/ReservationDialog'
import Modal from '../components/Modal'
import SessionReceipt from '../components/SessionReceipt'
import StationMap from '../components/StationMap'
import { useAuth } from '../context/AuthContext'
import { usePolling } from '../hooks/usePolling'
import type { StoredSession } from '../lib/activeSession'
import { formatDuration, formatDateTime, formatVnd } from '../lib/format'
import { formatRouteDistance, routeDisplaySteps } from '../lib/routeSteps'

interface Flash {
    kind: 'error' | 'success'
    text: string
}

export default function MapPage() {
    const { user, refresh } = useAuth()
    const navigate = useNavigate()

    const [stations, setStations] = useState<Station[]>([])
    const stationsRequest = useRef(0)
    const [coords, setCoords] = useState<GeolocationCoordinates | null>(null)
    const [query, setQuery] = useState('')
    const [params, setParams] = useSearchParams()
    const stationParam = Number(params.get("station"))
    const selectedId = Number.isSafeInteger(stationParam) && stationParam > 0 ? stationParam : null
    const setSelectedId = (id: number | null) => setParams(id ? { station: String(id) } : {}, { replace: true })
    const [detail, setDetail] = useState<StationDetail | null>(null)
    const detailRequest = useRef(0)
    const [flash, setFlash] = useState<Flash | null>(null)
    const [busyCharger, setBusyCharger] = useState<number | null>(null)
    const [reserveTarget, setReserveTarget] = useState<Charger | null>(null)
    const [active, setActive] = useState<StoredSession | null>(null)
    const [bill, setBill] = useState<SessionInfo | null>(null)
    const [confirmStop, setConfirmStop] = useState(false)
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
        if (flash?.kind !== 'success') return
        const timer = window.setTimeout(() => setFlash(null), 6000)
        return () => window.clearTimeout(timer)
    }, [flash])

    const fetchStations = useCallback(async () => {
        const request = ++stationsRequest.current
        try {
            let suffix = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : ''
            if (coords) suffix += (suffix ? '&' : '?') + 'lat=' + coords.latitude + '&lon=' + coords.longitude
            const data = await api<Station[]>(`/stations${suffix}`)
            if (request === stationsRequest.current) setStations(data)
        } catch (error) {
            if (request === stationsRequest.current) setFlash({ kind: 'error', text: errorMessage(error) })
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
                        deadline: current.deadline,
                        deadlineReason: current.deadline_reason,
                    }
                    setActive(stored)
                }
            })
            .catch(error => { if (!cancelled) setFlash({ kind: 'error', text: errorMessage(error) }) })
        return () => {
            cancelled = true
        }
    }, [user?.id])

    usePolling(fetchStations, 10000)
    useEffect(() => () => { stationsRequest.current++ }, [fetchStations])

    const fetchDetail = useCallback(async () => {
        const request = ++detailRequest.current
        if (selectedId === null) {
            setDetail(null)
            return
        }
        try {
            const data = await api<StationDetail>(`/stations/${selectedId}`)
            if (request === detailRequest.current) setDetail(data)

        } catch (error) {
            if (request === detailRequest.current) setFlash({ kind: 'error', text: errorMessage(error) })
        }
    }, [selectedId, user?.id])

    usePolling(fetchDetail, 5000, selectedId !== null)
    useEffect(() => {
        return () => { detailRequest.current++ }
    }, [selectedId, user?.id])

    const selectedStation = useMemo<Station | null>(() => {
        if (selectedId === null) return null
        return detail?.station.id === selectedId ? detail.station : stations.find(station => station.id === selectedId) ?? null
    }, [selectedId, stations, detail])

    const activeId = active?.id
    const checkSession = useCallback(async () => {
        if (!activeId || !user) return
        const token = getToken()
        try {
            const info = await api<SessionInfo>('/sessions/' + activeId)
            if (getToken() !== token) return
            if (info.status === 'completed') {
                setBill(info)
                setFlash(null)
                setConfirmStop(false)
                setActive(null)
                await refresh()
                await fetchDetail()
            } else {
                setActive(previous => previous?.id === info.id ? { ...previous, deadline: info.deadline, deadlineReason: info.deadline_reason } : previous)
            }
        } catch (error) {
            setFlash({ kind: 'error', text: errorMessage(error) })
        }
    }, [activeId, user?.id, refresh, fetchDetail])
    usePolling(checkSession, 3000, Boolean(active && user))

    const activeElapsedSeconds = active
        ? Math.max(0, Math.floor((Math.min(now, active.deadline ? Date.parse(active.deadline) : now) - Date.parse(active.startTime)) / 1000))
        : 0
    const activeEstimate = active
        ? Math.max(0, ((activeElapsedSeconds - (user?.bonus_seconds ?? 0)) / 3600) * active.pricePerHour)
        : 0

    const handleStart = async (charger: Charger) => {
        if (!user) return navigate('/login' + (selectedId ? '?station=' + selectedId : ''))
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
                deadline: session.deadline,
                deadlineReason: session.deadline_reason,
            }
            setActive(stored)
            setFlash({ kind: 'success', text: 'Đã bắt đầu phiên sạc.' + (session.deadline ? ' Giờ dừng dự kiến: ' + formatDateTime(session.deadline) + '.' : '') })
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
        setConfirmStop(false)
        setBusyCharger(active.chargerId)
        try {
            const session = await api<SessionInfo>(`/sessions/${active.id}/stop`, {
                method: 'POST',
            })
            setActive(null)
            setBill(session)
            setFlash(null)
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
            navigate('/login' + (selectedId ? '?station=' + selectedId : ''))
            return
        }
        setReserveTarget(charger)
    }

    const isMine = (charger: Charger): boolean => {
        if (!active) return false
        return charger.active_session?.id === active.id
    }

    return (
        <div className="relative flex h-[calc(100dvh-7rem)] lg:h-[calc(100dvh-4rem)] flex-col lg:flex-row">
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
                        role={flash.kind === 'error' ? 'alert' : 'status'}
                        className={`absolute left-1/2 top-4 z-30 w-[min(92%,32rem)] -translate-x-1/2 rounded-xl px-4 py-3 text-sm shadow-lg ${flash.kind === 'error'
                                ? 'bg-rose-600 text-white'
                                : 'bg-emerald-600 text-white'
                            }`}
                    >
                        {flash.text}
                        <button type="button" className="ml-2 underline" onClick={() => setFlash(null)}>Đóng</button>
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
                        if (!navigator.geolocation) return setFlash({ kind: 'error', text: 'Trình duyệt không hỗ trợ định vị.' })
                        navigator.geolocation.getCurrentPosition(p => {
                            setSelectedId(null)
                            setCoords(p.coords)
                        }, () => setFlash({ kind: 'error', text: 'Không xác định được vị trí. Hãy tìm theo địa chỉ.' }))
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
                            {active.deadline && <p className="mt-1 text-sm font-semibold text-amber-900">Dự kiến dừng lúc {formatDateTime(active.deadline)} · {active.deadlineReason === 'handover' ? 'Đến lượt đặt tiếp theo' : 'Hết nguồn chi trả'}</p>}
                            <div className="mt-2 flex gap-2">
                                <button
                                    type="button"
                                    onClick={() => setConfirmStop(true)}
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

                            {detail?.station.id === selectedId ? (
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
                                            onStop={() => setConfirmStop(true)}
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
                    charger={detail?.chargers.find(c => c.id === reserveTarget.id) ?? reserveTarget}
                    station={selectedStation}
                    onClose={() => setReserveTarget(null)}
                    onCreated={() => {
                        setFlash({ kind: 'success', text: 'Đã đặt trước và trừ tiền cọc thành công.' })
                        void fetchDetail()
                    }}
                />
            )}

            {confirmStop && active && <Modal title="Xác nhận kết thúc phiên" onClose={() => setConfirmStop(false)}>
                <p className="mt-4 text-sm">Trụ {active.chargerCode}. Phí tạm tính {formatVnd(activeEstimate)}. Hệ thống sẽ quyết toán theo thời điểm kết thúc thực tế.</p>
                <button type="button" onClick={handleStop} disabled={busyCharger !== null} className="mt-5 w-full rounded-lg bg-rose-600 px-4 py-2 font-semibold text-white">Xác nhận kết thúc</button>
            </Modal>}
            {bill && <SessionReceipt session={bill} onClose={() => setBill(null)} />}
        </div>
    )
}
