import type { Charger } from '../api/types'
import { formatTime, formatVnd } from '../lib/format'
import StatusBadge from './StatusBadge'

interface Props {
    charger: Charger
    pricePerHour: number
    isMine: boolean
    busy: boolean
    isLoggedIn: boolean
    onReserve: (charger: Charger) => void
    onStart: (charger: Charger) => void
    onStop: () => void
}

export default function ChargerCard({
    charger,
    pricePerHour,
    isMine,
    busy,
    isLoggedIn,
    onReserve,
    onStart,
    onStop,
}: Props) {
    const canStart = charger.status !== 'offline' && !charger.is_charging

    return (
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-start justify-between gap-2">
                <div>
                    <p className="font-semibold text-slate-800">Trụ {charger.code}</p>
                    <p className="text-xs text-slate-500">{formatVnd(pricePerHour)} / giờ</p>
                </div>
                <StatusBadge status={charger.status} reserved={charger.reserved_now} />
            </div>

            {charger.active_session && (
                <p className="mt-2 text-xs text-amber-600">
                    Phiên bắt đầu lúc {formatTime(charger.active_session.start_time)}

                </p>
            )}

            {charger.reservations && charger.reservations.length > 0 && (
                <div className="mt-2 rounded-lg bg-slate-50 px-2.5 py-2 text-xs text-slate-600">
                    <p className="font-medium text-slate-700">Lịch đã đặt:</p>
                    <ul className="mt-1 space-y-0.5">
                        {charger.reservations.map((res) => (
                            <li key={res.id}>
                                {formatTime(res.start_time)} – {formatTime(res.end_time)}
                            </li>
                        ))}
                    </ul>
                </div>
            )}

            {charger.next_reservation && !charger.reserved_now && (
                <p className="mt-2 text-sm text-sky-700">Bàn giao lúc {formatTime(charger.next_reservation.start_time)}</p>
            )}
            {charger.reserved_now && !isMine && !charger.is_charging && (
                <p className="mt-2 text-xs text-sky-700">
                    Trụ đang được giữ cho người đặt trước, người khác không thể bắt đầu sạc.
                </p>
            )}

            <div className="mt-3 flex flex-wrap gap-2">
                {isMine ? (
                    <button
                        type="button"
                        onClick={onStop}
                        disabled={busy}
                        className="rounded-lg bg-rose-600 px-3 py-2 text-sm font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
                    >
                        Kết thúc phiên
                    </button>
                ) : (
                    canStart && (
                        <button
                            type="button"
                            onClick={() => onStart(charger)}
                            disabled={busy}
                            className="rounded-lg bg-emerald-600 px-3 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
                        >
                            {isLoggedIn ? 'Bắt đầu sạc' : 'Đăng nhập để sạc'}
                        </button>
                    )
                )}

                <button
                    type="button"
                    onClick={() => onReserve(charger)}
                    disabled={charger.status === 'offline' || busy}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                >
                    Đặt trước
                </button>

                {!isLoggedIn && (
                    <p className="w-full text-xs text-slate-500">
                        Đăng nhập để sạc ngay hoặc đặt trước.
                    </p>
                )}
            </div>
        </div>
    )
}
