import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, errorMessage } from '../api/client'
import type { Charger, Reservation, Station } from '../api/types'
import { useAuth } from '../context/AuthContext'
import { formatDuration, formatVnd, roundUpToNextHalfHour, toDateTimeInputValue } from '../lib/format'

const RESERVATION_LEAD_MS = 60 * 60 * 1000

interface Props {
    charger: Charger | null
    station: Station
    onClose: () => void
    onCreated: (reservation: Reservation) => void
}

export default function ReservationDialog({ charger, station, onClose, onCreated }: Props) {
    const { refresh, user } = useAuth()
    const [start, setStart] = useState('')
    const [end, setEnd] = useState('')
    const [busy, setBusy] = useState(false)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        if (!charger) return
        const startDate = roundUpToNextHalfHour(new Date(Date.now() + RESERVATION_LEAD_MS))
        const endDate = new Date(startDate.getTime() + 60 * 60 * 1000)
        setStart(toDateTimeInputValue(startDate))
        setEnd(toDateTimeInputValue(endDate))
        setError(null)
        setBusy(false)
    }, [charger])

    if (!charger) return null

    const startDate = start ? new Date(start) : null
    const endDate = end ? new Date(end) : null
    const hours =
        startDate && endDate ? Math.max(0, (endDate.getTime() - startDate.getTime()) / 3_600_000) : 0
    const deposit = hours * station.price_per_hour

    const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault()
        setError(null)

        if (!startDate || !endDate) {
            setError('Vui lòng chọn thời gian bắt đầu và kết thúc.')
            return
        }
        if (startDate.getTime() < Date.now() + RESERVATION_LEAD_MS) {
            setError('Chỉ được đặt trước ít nhất 1 tiếng.')
            return
        }
        if (endDate.getTime() - startDate.getTime() < 15 * 60 * 1000) {
            setError('Thời lượng đặt trước tối thiểu 15 phút.')
            return
        }

        setBusy(true)
        try {
            const reservation = await api<Reservation>('/reservations', {
                method: 'POST',
                body: {
                    charger_id: charger.id,
                    start_time: startDate.toISOString(),
                    end_time: endDate.toISOString(),
                },
            })
            await refresh()
            onCreated(reservation)
            onClose()
        } catch (submitError) {
            setError(errorMessage(submitError))
        } finally {
            setBusy(false)
        }
    }

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
            <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
                <div className="flex items-start justify-between">
                    <div>
                        <h2 className="text-lg font-semibold">Đặt trước trụ {charger.code}</h2>
                        <p className="text-sm text-slate-500">{station.address}</p>
                    </div>
                    <button
                        type="button"
                        onClick={onClose}
                        className="rounded-md px-2 py-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                        aria-label="Đóng"
                    >
                        ✕
                    </button>
                </div>

                <form className="mt-4 space-y-4" onSubmit={handleSubmit}>
                    <label className="block text-sm font-medium text-slate-600">
                        Bắt đầu
                        <input
                            type="datetime-local"
                            value={start}
                            onChange={(event) => setStart(event.target.value)}
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
                        />
                    </label>

                    <label className="block text-sm font-medium text-slate-600">
                        Kết thúc
                        <input
                            type="datetime-local"
                            value={end}
                            onChange={(event) => setEnd(event.target.value)}
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
                        />
                    </label>

                    <div className="rounded-lg bg-slate-50 p-3 text-sm text-slate-600">
                        <div className="flex justify-between">
                            <span>Thời lượng</span>
                            <span className="font-medium">{hours.toFixed(2)} giờ</span>
                        </div>
                        <div className="mt-1 flex justify-between">
                            <span>Tiền cọc dự kiến</span>
                            <span className="font-semibold text-slate-800">{formatVnd(deposit)}</span>
                        </div>
                        <p className="mt-2 text-xs text-slate-500">
                            Thưởng còn {formatDuration(user?.bonus_seconds ?? 0)}. Cọc được trừ đủ ngay khi đặt, thưởng áp dụng khi chốt phiên. Huỷ trước giờ bắt đầu ≥ 1 giờ hoàn 100%, dưới 1 giờ hoàn 50%.
                        </p>
                    </div>

                    {error && <p className="text-sm text-rose-600">{error}</p>}

                    <div className="flex justify-end gap-2">
                        <button
                            type="button"
                            onClick={onClose}
                            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                        >
                            Huỷ
                        </button>
                        <button
                            type="submit"
                            disabled={busy}
                            className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold text-white hover:bg-sky-700 disabled:opacity-60"
                        >
                            {busy ? 'Đang đặt...' : 'Xác nhận đặt trước'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    )
}
