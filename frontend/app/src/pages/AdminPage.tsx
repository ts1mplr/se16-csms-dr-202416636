import { describePayment } from '../lib/ledger'
import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, errorMessage } from '../api/client'
import type {
    Charger,
    ChargerStatusResult,
    Overview,
    Payment,
    Reservation,
    SessionInfo,
    Station,
    StationDetail,
} from '../api/types'
import { useDecision } from '../hooks/useDecision'
import { usePolling } from '../hooks/usePolling'
import { formatDateTime, formatVnd, reservationStatusLabel } from '../lib/format'

type Tab = 'stations' | 'sessions' | 'reservations' | 'payments'

const TABS: { id: Tab; label: string }[] = [
    { id: 'stations', label: 'Trạm & Trụ' },
    { id: 'sessions', label: 'Phiên sạc' },
    { id: 'reservations', label: 'Đặt trước' },
    { id: 'payments', label: 'Thanh toán' },
]

export default function AdminPage() {
    const { ask, dialog } = useDecision()
    const [tab, setTab] = useState<Tab>('stations')
    const [overview, setOverview] = useState<Overview | null>(null)
    const [stations, setStations] = useState<Station[]>([])
    const [details, setDetails] = useState<Record<number, StationDetail>>({})
    const [expandedId, setExpandedId] = useState<number | null>(null)
    const [sessions, setSessions] = useState<SessionInfo[]>([])
    const [reservations, setReservations] = useState<Reservation[]>([])
    const [payments, setPayments] = useState<Payment[]>([])

    const [error, setError] = useState<string | null>(null)
    const [flash, setFlash] = useState<string | null>(null)
    const [busy, setBusy] = useState(false)

    const [formOpen, setFormOpen] = useState(false)
    const [editingId, setEditingId] = useState<number | null>(null)
    const [address, setAddress] = useState('')
    const [lat, setLat] = useState('21.0285')
    const [lon, setLon] = useState('105.8542')
    const [price, setPrice] = useState('30000')
    const [newChargerCode, setNewChargerCode] = useState('')

    useEffect(() => {
        if (!flash) return
        const timer = window.setTimeout(() => setFlash(null), 7000)
        return () => window.clearTimeout(timer)
    }, [flash])

    const loadOverview = useCallback(async () => {
        try {
            setOverview(await api<Overview>('/admin/overview'))
        } catch (loadError) {
            setError(errorMessage(loadError))
        }
    }, [])

    const loadStations = useCallback(async () => {
        try {
            setStations(await api<Station[]>('/admin/stations'))
        } catch (loadError) {
            setError(errorMessage(loadError))
        }
    }, [])

    const loadDetail = useCallback(async (stationId: number) => {
        try {
            const detail = await api<StationDetail>(`/admin/stations/${stationId}`)
            setDetails((previous) => ({ ...previous, [stationId]: detail }))
        } catch (loadError) {
            setError(errorMessage(loadError))
        }
    }, [])

    const loadExpanded = useCallback(async () => {
        if (expandedId !== null) {
            await loadDetail(expandedId)
        }
    }, [expandedId, loadDetail])

    const loadHistory = useCallback(async () => {
        try {
            if (tab === 'sessions') {
                setSessions(await api<SessionInfo[]>('/admin/sessions'))
            } else if (tab === 'reservations') {
                setReservations(await api<Reservation[]>('/admin/reservations'))
            } else if (tab === 'payments') {
                setPayments(await api<Payment[]>('/admin/payments'))
            }
        } catch (loadError) {
            setError(errorMessage(loadError))
        }
    }, [tab])

    usePolling(loadOverview, 10000)
    usePolling(loadStations, 10000)
    usePolling(loadExpanded, 5000, expandedId !== null)

    useEffect(() => {
        void loadHistory()
    }, [loadHistory])
    usePolling(loadHistory, 10000, tab !== 'stations')

    const resetForm = () => {
        setAddress('')
        setLat('21.0285')
        setLon('105.8542')
        setPrice('30000')
        setEditingId(null)
    }

    const openCreateForm = () => {
        resetForm()
        setFormOpen(true)
    }

    const openEditForm = (station: Station) => {
        setEditingId(station.id)
        setAddress(station.address)
        setLat(String(station.lat))
        setLon(String(station.lon))
        setPrice(String(station.price_per_hour))
        setFormOpen(true)
    }

    const submitStation = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault()
        setBusy(true)
        setError(null)
        const currentId = editingId
        if (!lat.trim() || !Number.isFinite(Number(lat)) || Math.abs(Number(lat)) > 90 ||
            !lon.trim() || !Number.isFinite(Number(lon)) || Math.abs(Number(lon)) > 180 ||
            !Number.isInteger(Number(price)) || Number(price) < 1 || Number(price) > 99999999) {
            setError('Vĩ độ phải từ -90 đến 90, kinh độ từ -180 đến 180 và đơn giá nguyên từ 1 đến 99.999.999 ₫.')
            setBusy(false)
            return
        }
        try {
            const body = {
                address: address.trim(),
                lat: Number(lat),
                lon: Number(lon),
                price_per_hour: Number(price),
            }
            if (currentId === null) {
                await api<Station>('/admin/stations', { method: 'POST', body })
                setFlash('Đã thêm trạm sạc mới.')
            } else {
                await api<Station>(`/admin/stations/${currentId}`, { method: 'PUT', body })
                setFlash('Đã cập nhật trạm sạc.')
            }
            setFormOpen(false)
            resetForm()
            await loadStations()
            await loadOverview()
            if (currentId !== null) await loadDetail(currentId)
        } catch (submitError) {
            setError(errorMessage(submitError))
        } finally {
            setBusy(false)
        }
    }

    const removeStation = async (station: Station) => {
        if (!await ask("Xóa trạm", `Xóa trạm "${station.address}"?`)) return
        setBusy(true)
        setError(null)
        try {
            await api(`/admin/stations/${station.id}`, { method: 'DELETE' })
            setFlash('Đã xóa trạm sạc.')
            if (expandedId === station.id) setExpandedId(null)
            await loadStations()
            await loadOverview()
        } catch (deleteError) {
            setError(errorMessage(deleteError))
        } finally {
            setBusy(false)
        }
    }

    const addCharger = async (stationId: number) => {
        const code = newChargerCode.trim()
        if (!code) {
            setError('Vui lòng nhập mã trụ.')
            return
        }
        setBusy(true)
        setError(null)
        try {
            await api(`/admin/stations/${stationId}/chargers`, {
                method: 'POST',
                body: { code },
            })
            setNewChargerCode('')
            setFlash(`Đã thêm trụ ${code}.`)
            await loadDetail(stationId)
            await loadStations()
            await loadOverview()
        } catch (createError) {
            setError(errorMessage(createError))
        } finally {
            setBusy(false)
        }
    }

    const renameCharger = async (charger: Charger) => {
        const code = await ask('Đổi mã trụ', 'Nhập mã trụ mới.', charger.code)
        if (!code || code.trim() === '' || code === charger.code) return
        setBusy(true)
        setError(null)
        try {
            await api(`/admin/chargers/${charger.id}`, {
                method: 'PUT',
                body: { code: code.trim() },
            })
            setFlash('Đã đổi mã trụ.')
            if (expandedId !== null) await loadDetail(expandedId)
        } catch (renameError) {
            setError(errorMessage(renameError))
        } finally {
            setBusy(false)
        }
    }

    const removeCharger = async (charger: Charger) => {
        if (!await ask("Xóa trụ", `Xóa trụ ${charger.code}?`)) return
        setBusy(true)
        setError(null)
        try {
            await api(`/admin/chargers/${charger.id}`, { method: 'DELETE' })
            setFlash(`Đã xóa trụ ${charger.code}.`)
            if (expandedId !== null) await loadDetail(expandedId)
            await loadStations()
            await loadOverview()
        } catch (deleteError) {
            setError(errorMessage(deleteError))
        } finally {
            setBusy(false)
        }
    }

    const changeStatus = async (charger: Charger, next: 'offline' | 'available') => {
        if (
            next === 'offline' &&
            !await ask(
                "Xác nhận báo sự cố",
                'Phiên bị ảnh hưởng: ' + (charger.active_session?.id ?? 'Không có') +
                '\nLịch còn hiệu lực: ' + (charger.reservations?.map(r => '#' + r.id + ' (' + formatDateTime(r.start_time) + ')').join(', ') || 'Không có') + '\n' +
                `Chuyển trụ ${charger.code} sang bảo trì?\nPhiên đang sạc sẽ bị ngắt và hoàn 100% tiền, ` +
                'toàn bộ lịch đặt trước cũng được hoàn cọc 100%.',
            )
        ) {
            return
        }
        const reason = await ask('Lý do thay đổi trạng thái trụ', 'Nhập lý do để lưu vào lịch sử vận hành.', next === 'offline' ? 'Sự cố trụ' : 'Đã kiểm tra trụ')
        if (!reason) return
        setBusy(true)
        setError(null)
        try {
            const result = await api<ChargerStatusResult>(
                `/chargers/${charger.id}`,
                { method: 'PATCH', body: { status: next, reason } },
            )
            if (next === 'offline') {
                setFlash(
                    `Đã chuyển trụ ${charger.code} sang bảo trì: ngắt ${result.stopped_sessions} phiên, ` +
                    `hoàn ${result.refunded_reservations} lịch đặt trước.`,
                )
            } else {
                setFlash(`Đã mở lại trụ ${charger.code}.`)
            }
            if (expandedId !== null) await loadDetail(expandedId)
            await loadStations()
            await loadOverview()
        } catch (statusError) {
            setError(errorMessage(statusError))
        } finally {
            setBusy(false)
        }
    }

    const expandedDetail = expandedId !== null ? details[expandedId] : undefined

    return (
        <div className="mx-auto w-full max-w-6xl space-y-5 px-4 py-6">
            {dialog}
            <div>
                <h1 className="text-2xl font-bold text-slate-900">Bảng điều khiển quản trị</h1>
                <p className="text-sm text-slate-500">
                    Quản lý trạm, trụ sạc, theo dõi phiên sạc và thanh toán.
                </p>
            </div>

            {error && (
                <p role="alert" className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>
            )}
            {flash && (
                <p role="status" className="rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{flash}</p>
            )}

            {overview && (
                <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
                    {[
                        { label: 'Trạm sạc', value: String(overview.total_stations) },
                        { label: 'Tổng trụ', value: String(overview.total_chargers) },
                        { label: 'Sẵn sàng', value: String(overview.chargers_available) },
                        { label: 'Đang sạc', value: String(overview.chargers_charging) },
                        { label: 'Bảo trì', value: String(overview.chargers_offline) },
                        { label: 'Doanh thu', value: formatVnd(overview.total_revenue) },
                    ].map((item) => (
                        <div key={item.label} className="rounded-xl bg-white p-4 shadow-sm">
                            <p className="text-xs uppercase tracking-wide text-slate-500">{item.label}</p>
                            <p className="mt-1 text-lg font-bold text-slate-900">{item.value}</p>
                        </div>
                    ))}
                </div>
            )}

            <div className="flex flex-wrap gap-2">
                {TABS.map((item) => (
                    <button
                        key={item.id}
                        type="button"
                        onClick={() => setTab(item.id)}
                        className={`rounded-lg px-4 py-2 text-sm font-medium transition ${tab === item.id
                                ? 'bg-sky-600 text-white'
                                : 'bg-white text-slate-600 shadow-sm hover:bg-slate-50'
                            }`}
                    >
                        {item.label}
                    </button>
                ))}
            </div>

            {tab === 'stations' && (
                <div className="space-y-4">
                    <div className="flex justify-end">
                        <button
                            type="button"
                            onClick={openCreateForm}
                            className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold text-white hover:bg-sky-700"
                        >
                            + Thêm trạm
                        </button>
                    </div>

                    {formOpen && (
                        <form
                            noValidate
                            onSubmit={submitStation}
                            className="grid gap-3 rounded-2xl bg-white p-5 shadow-sm md:grid-cols-2"
                        >
                            <h2 className="text-base font-semibold text-slate-800 md:col-span-2">
                                {editingId === null ? 'Thêm trạm sạc' : 'Sửa trạm sạc'}
                            </h2>
                            <label className="block text-sm font-medium text-slate-600 md:col-span-2">
                                Địa chỉ
                                <input
                                    value={address}
                                    onChange={(event) => setAddress(event.target.value)}
                                    required
                                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-sky-500 focus:outline-none"
                                />
                            </label>
                            <label className="block text-sm font-medium text-slate-600">
                                Vĩ độ (lat)
                                <input
                                    type="number" min={-90} max={90} step="any"
                                    value={lat}
                                    onChange={(event) => setLat(event.target.value)}
                                    required
                                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-sky-500 focus:outline-none"
                                />
                            </label>
                            <label className="block text-sm font-medium text-slate-600">
                                Kinh độ (lon)
                                <input
                                    type="number" min={-180} max={180} step="any"
                                    value={lon}
                                    onChange={(event) => setLon(event.target.value)}
                                    required
                                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-sky-500 focus:outline-none"
                                />
                            </label>
                            <label className="block text-sm font-medium text-slate-600">
                                Đơn giá (VND/giờ)
                                <input
                                    type="number"
                                    min={1}
                                    value={price}
                                    onChange={(event) => setPrice(event.target.value)}
                                    required
                                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-sky-500 focus:outline-none"
                                />
                            </label>
                            <div className="flex items-end justify-end gap-2 md:col-span-2">
                                <button
                                    type="button"
                                    onClick={() => {
                                        setFormOpen(false)
                                        resetForm()
                                    }}
                                    className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                                >
                                    Hủy
                                </button>
                                <button
                                    type="submit"
                                    disabled={busy}
                                    className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold text-white hover:bg-sky-700 disabled:opacity-60"
                                >
                                    Lưu
                                </button>
                            </div>
                        </form>
                    )}

                    <div className="space-y-3">
                        {stations.map((station) => (
                            <div key={station.id} className="rounded-2xl bg-white p-5 shadow-sm">
                                <div className="flex flex-wrap items-start justify-between gap-3">
                                    <div>
                                        <p className="font-semibold text-slate-800">{station.address}</p>
                                        <p className="mt-1 text-xs text-slate-500">
                                            {formatVnd(station.price_per_hour)} / giờ · {station.charger_count} trụ ·
                                            toạ độ ({station.lat.toFixed(5)}, {station.lon.toFixed(5)})
                                        </p>
                                    </div>
                                    <div className="flex flex-wrap gap-2">
                                        <button
                                            type="button"
                                            onClick={() => {
                                                const next = expandedId === station.id ? null : station.id
                                                setExpandedId(next)
                                                if (next !== null) void loadDetail(next)
                                            }}
                                            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                                        >
                                            {expandedId === station.id ? 'Ẩn trụ' : 'Xem trụ'}
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => openEditForm(station)}
                                            className="rounded-lg border border-sky-300 px-3 py-1.5 text-xs font-semibold text-sky-700 hover:bg-sky-50"
                                        >
                                            Sửa
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => void removeStation(station)}
                                            className="rounded-lg border border-rose-300 px-3 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50"
                                        >
                                            Xóa
                                        </button>
                                    </div>
                                </div>

                                {expandedId === station.id && (
                                    <div className="mt-4 border-t border-slate-100 pt-4">
                                        {expandedDetail ? (
                                            <>
                                                <div className="overflow-x-auto">
                                                    <table className="w-full min-w-[640px] text-left text-sm">
                                                        <thead className="text-xs uppercase tracking-wide text-slate-500">
                                                            <tr>
                                                                <th className="py-2 pr-4">Mã trụ</th>
                                                                <th className="py-2 pr-4">Trạng thái</th>
                                                                <th className="py-2 pr-4">Phiên hiện tại</th>
                                                                <th className="py-2 pr-4">Lịch kế tiếp</th>
                                                                <th className="py-2 text-right">Thao tác</th>
                                                            </tr>
                                                        </thead>
                                                        <tbody className="divide-y divide-slate-100">
                                                            {expandedDetail.chargers.map((charger) => (
                                                                <tr key={charger.id}>
                                                                    <td className="py-2 pr-4 font-medium text-slate-800">
                                                                        {charger.code}
                                                                    </td>
                                                                    <td className="py-2 pr-4">
                                                                        <span
                                                                            className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${charger.status === 'offline'
                                                                                    ? 'bg-slate-200 text-slate-600'
                                                                                    : charger.status === 'charging'
                                                                                        ? 'bg-amber-100 text-amber-700'
                                                                                        : 'bg-emerald-100 text-emerald-700'
                                                                                }`}
                                                                        >
                                                                            {charger.status === 'offline'
                                                                                ? 'Bảo trì'
                                                                                : charger.status === 'charging'
                                                                                    ? 'Đang sạc'
                                                                                    : 'Sẵn sàng'}
                                                                        </span>
                                                                        {charger.status_reason && <p className="text-xs text-slate-500">{charger.status_reason}</p>}
                                                                        {charger.reserved_now && (
                                                                            <span className="ml-1 inline-flex rounded-full bg-sky-100 px-2 py-0.5 text-xs text-sky-700">
                                                                                Giữ chỗ
                                                                            </span>
                                                                        )}
                                                                    </td>
                                                                    <td className="py-2 pr-4 text-xs text-slate-500">
                                                                        {charger.active_session
                                                                            ? `${formatDateTime(charger.active_session.start_time)}`
                                                                            : '—'}
                                                                    </td>
                                                                    <td className="py-2 pr-4 text-xs text-slate-500">
                                                                        {charger.next_reservation
                                                                            ? `${formatDateTime(charger.next_reservation.start_time)} → ${formatDateTime(charger.next_reservation.end_time)}`
                                                                            : '—'}
                                                                    </td>
                                                                    <td className="py-2">
                                                                        <div className="flex flex-wrap justify-end gap-1">
                                                                            {charger.status === 'offline' ? (
                                                                                <button
                                                                                    type="button"
                                                                                    onClick={() => void changeStatus(charger, 'available')}
                                                                                    disabled={busy}
                                                                                    className="rounded-md border border-emerald-300 px-2 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-50 disabled:opacity-60"
                                                                                >
                                                                                    Mở lại
                                                                                </button>
                                                                            ) : (
                                                                                <button
                                                                                    type="button"
                                                                                    onClick={() => void changeStatus(charger, 'offline')}
                                                                                    disabled={busy}
                                                                                    className="rounded-md border border-amber-300 px-2 py-1 text-xs font-semibold text-amber-700 hover:bg-amber-50 disabled:opacity-60"
                                                                                >
                                                                                    Bảo trì
                                                                                </button>
                                                                            )}
                                                                            <button
                                                                                type="button"
                                                                                onClick={() => void renameCharger(charger)}
                                                                                disabled={busy}
                                                                                className="rounded-md border border-slate-300 px-2 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-60"
                                                                            >
                                                                                Đổi mã
                                                                            </button>
                                                                            <button
                                                                                type="button"
                                                                                onClick={() => void removeCharger(charger)}
                                                                                disabled={busy}
                                                                                className="rounded-md border border-rose-300 px-2 py-1 text-xs font-semibold text-rose-600 hover:bg-rose-50 disabled:opacity-60"
                                                                            >
                                                                                Xóa
                                                                            </button>
                                                                        </div>
                                                                    </td>
                                                                </tr>
                                                            ))}
                                                        </tbody>
                                                    </table>
                                                </div>

                                                <div className="mt-3 flex flex-wrap items-end gap-2">
                                                    <label className="text-sm font-medium text-slate-600">
                                                        Mã trụ mới
                                                        <input
                                                            value={newChargerCode}
                                                            onChange={(event) => setNewChargerCode(event.target.value)}
                                                            placeholder="VD: HT-04"
                                                            className="ml-2 rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-sky-500 focus:outline-none"
                                                        />
                                                    </label>
                                                    <button
                                                        type="button"
                                                        onClick={() => void addCharger(station.id)}
                                                        disabled={busy}
                                                        className="rounded-lg bg-slate-800 px-3 py-1.5 text-sm font-semibold text-white hover:bg-slate-900 disabled:opacity-60"
                                                    >
                                                        + Thêm trụ
                                                    </button>
                                                </div>
                                            </>
                                        ) : (
                                            <p className="text-sm text-slate-500">Đang tải danh sách trụ...</p>
                                        )}
                                    </div>
                                )}
                            </div>
                        ))}
                        {stations.length === 0 && (
                            <p className="rounded-2xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
                                Chưa có trạm sạc nào.
                            </p>
                        )}
                    </div>
                </div>
            )}

            {tab === 'sessions' && (
                <div className="overflow-x-auto rounded-2xl bg-white p-5 shadow-sm">
                    <table className="w-full min-w-[820px] text-left text-sm">
                        <thead className="text-xs uppercase tracking-wide text-slate-500">
                            <tr>
                                <th className="py-2 pr-4">#</th>
                                <th className="py-2 pr-4">Trụ / Trạm</th>
                                <th className="py-2 pr-4">Người dùng</th>
                                <th className="py-2 pr-4">Bắt đầu</th>
                                <th className="py-2 pr-4">Kết thúc</th>
                                <th className="py-2 pr-4">Tổng tiền</th>
                                <th className="py-2">Trạng thái</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {sessions.map((session) => (
                                <tr key={session.id}>
                                    <td className="py-2 pr-4 text-slate-400">#{session.id}</td>
                                    <td className="py-2 pr-4">
                                        <p className="font-medium text-slate-800">{session.charger_code}</p>
                                        <p className="text-xs text-slate-500">{session.station_address}</p>
                                    </td>
                                    <td className="py-2 pr-4 text-slate-600">
                                        {`user #${session.user_id}`}
                                    </td>
                                    <td className="py-2 pr-4 text-slate-600">{formatDateTime(session.start_time)}</td>
                                    <td className="py-2 pr-4 text-slate-600">{formatDateTime(session.end_time)}</td>
                                    <td className="py-2 pr-4 font-medium">{formatVnd(session.total_amount)}</td>
                                    <td className="py-2 text-slate-600">
                                        {session.status === 'charging' ? 'Đang sạc' : 'Hoàn tất'}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                    {sessions.length === 0 && (
                        <p className="py-6 text-center text-sm text-slate-500">Chưa có phiên sạc nào.</p>
                    )}
                </div>
            )}

            {tab === 'reservations' && (
                <div className="overflow-x-auto rounded-2xl bg-white p-5 shadow-sm">
                    <table className="w-full min-w-[820px] text-left text-sm">
                        <thead className="text-xs uppercase tracking-wide text-slate-500">
                            <tr>
                                <th className="py-2 pr-4">#</th>
                                <th className="py-2 pr-4">Trụ / Trạm</th>
                                <th className="py-2 pr-4">User</th>
                                <th className="py-2 pr-4">Khung giờ</th>
                                <th className="py-2 pr-4">Cọc</th>
                                <th className="py-2 pr-4">Đã hoàn</th>
                                <th className="py-2">Trạng thái</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {reservations.map((reservation) => (
                                <tr key={reservation.id}>
                                    <td className="py-2 pr-4 text-slate-400">#{reservation.id}</td>
                                    <td className="py-2 pr-4">
                                        <p className="font-medium text-slate-800">{reservation.charger_code}</p>
                                        <p className="text-xs text-slate-500">{reservation.station_address}</p>
                                    </td>
                                    <td className="py-2 pr-4 text-slate-600">user #{reservation.user_id}</td>
                                    <td className="py-2 pr-4 text-slate-600">
                                        {formatDateTime(reservation.start_time)}
                                        <br />
                                        <span className="text-xs text-slate-400">
                                            → {formatDateTime(reservation.end_time)}
                                        </span>
                                    </td>
                                    <td className="py-2 pr-4">{formatVnd(reservation.deposit_amount)}</td>
                                    <td className="py-2 pr-4">{formatVnd(reservation.refund_amount)}</td>
                                    <td className="py-2 text-slate-600">
                                        {reservationStatusLabel(reservation.status)}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                    {reservations.length === 0 && (
                        <p className="py-6 text-center text-sm text-slate-500">Chưa có lịch đặt nào.</p>
                    )}
                </div>
            )}

            {tab === 'payments' && (
                <div className="space-y-3">
                    {overview && (
                        <p className="text-sm text-slate-500">
                            Tổng doanh thu ghi nhận: {formatVnd(overview.total_revenue)} · Tổng tiền đã hoàn:{' '}
                            {formatVnd(overview.total_refunded)}
                        </p>
                    )}
                    <div className="overflow-x-auto rounded-2xl bg-white p-5 shadow-sm">
                        <table className="w-full min-w-[720px] text-left text-sm">
                            <thead className="text-xs uppercase tracking-wide text-slate-500">
                                <tr>
                                    <th className="py-2 pr-4">#</th>
                                    <th className="py-2 pr-4">Thời điểm</th>
                                    <th className="py-2 pr-4">Phiên</th>
                                    <th className="py-2 pr-4">Tài khoản</th>
                                    <th className="py-2 pr-4">Giao dịch / Trạm</th>
                                    <th className="py-2 text-right">Số tiền</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                                {payments.map((payment) => (
                                    <tr key={payment.id}>
                                        <td className="py-2 pr-4 text-slate-400">#{payment.id}</td>
                                        <td className="py-2 pr-4 text-slate-600">{formatDateTime(payment.paid_at)}</td>
                                        <td className="py-2 pr-4 text-slate-500">{payment.session_id ?? '—'}</td>
                                        <td className="py-2 pr-4 text-slate-600">
                                            {payment.username ?? (`user #${payment.user_id}`)}
                                        </td>
                                        <td className="py-2 pr-4">
                                            <p className="font-medium text-slate-800">{describePayment(payment)}</p>
                                            <p className="text-xs text-slate-500">{payment.station_address ?? ''}</p>
                                        </td>
                                        <td className="py-2 text-right font-medium">{formatVnd(payment.amount)}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                        {payments.length === 0 && (
                            <p className="py-6 text-center text-sm text-slate-500">Chưa có giao dịch nào.</p>
                        )}
                    </div>
                </div>
            )}
        </div>
    )
}
