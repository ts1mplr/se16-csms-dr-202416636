import { describePayment } from '../lib/ledger'
import { useCallback, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { api, errorMessage } from '../api/client'
import type { Payment, Reservation, SessionInfo } from '../api/types'
import TopUpDialog from '../components/TopUpDialog'
import { useAuth } from '../context/AuthContext'
import { usePolling } from '../hooks/usePolling'
import { formatDateTime, formatDuration, formatVnd } from '../lib/format'

const STATUS_LABEL: Record<string, string> = {
    booked: 'Đang giữ chỗ',
    closed: 'Đã đóng',
    cancelled: 'Đã hủy',
    no_show: 'Vắng mặt',
    fault: 'Sự cố',
    charging: 'Đang sạc',
    completed: 'Hoàn tất',
}

function StatusPill({ status }: { status: string }) {
    const active = status === 'booked' || status === 'charging'
    return (
        <span
            className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${active ? 'bg-sky-100 text-sky-700' : 'bg-slate-100 text-slate-600'
                }`}
        >
            {STATUS_LABEL[status] ?? status}
        </span>
    )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
    return (
        <section className="rounded-2xl bg-white p-5 shadow-sm">
            <h2 className="text-base font-semibold text-slate-800">{title}</h2>
            <div className="mt-3">{children}</div>
        </section>
    )
}

export default function ProfilePage() {
    const { user, refresh } = useAuth()
    const [topUpOpen, setTopUpOpen] = useState(false)
    const [reservations, setReservations] = useState<Reservation[]>([])
    const [sessions, setSessions] = useState<SessionInfo[]>([])
    const [payments, setPayments] = useState<Payment[]>([])
    const [error, setError] = useState<string | null>(null)
    const [busyId, setBusyId] = useState<number | null>(null)

    const load = useCallback(async () => {
        try {
            const [reservationList, sessionList, paymentList] = await Promise.all([
                api<Reservation[]>('/reservations/me'),
                api<SessionInfo[]>('/sessions/me'),
                api<Payment[]>('/wallet/payments'),
            ])
            setReservations(reservationList)
            setSessions(sessionList)
            setPayments(paymentList)
            await refresh()
            setError(null)
        } catch (loadError) {
            setError(errorMessage(loadError))
        }
    }, [refresh])

    usePolling(load, 15000)

    if (!user) return null

    const cancelReservation = async (reservation: Reservation) => {
        const now = Date.now()
        const remaining = Date.parse(reservation.start_time) - now
        const refund = remaining <= 0 ? 0 : Math.round(reservation.deposit_amount * (remaining >= 3600000 ? 1 : 0.5))
        if (!window.confirm('Hủy lịch trụ ' + reservation.charger_code + ' lúc ' + formatDateTime(reservation.start_time)
            + '? Xác nhận lúc ' + new Date(now).toLocaleString('vi-VN') + '. Dự kiến hoàn ' + formatVnd(refund)
            + ' theo giờ máy chủ khi nhận yêu cầu.')) return
        setBusyId(reservation.id)
        setError(null)
        try {
            await api(`/reservations/${reservation.id}/cancel`, { method: 'POST' })
            await refresh()
            await load()
        } catch (cancelError) {
            setError(errorMessage(cancelError))
        } finally {
            setBusyId(null)
        }
    }

    return (
        <div className="mx-auto w-full max-w-6xl space-y-5 px-4 py-6">
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl bg-gradient-to-r from-sky-600 to-emerald-600 p-6 text-white shadow">
                <div>
                    <p className="text-sm text-sky-100">Xin chào,</p>
                    <h1 className="text-2xl font-bold">{user.username}</h1>
                    <p className="mt-1 text-sm text-sky-100">
                        Số dư ví giả lập:{' '}
                        <span className="text-lg font-bold text-white">{formatVnd(user.balance)}</span>
                        <p className="text-sm">Thưởng còn {formatDuration(user.bonus_seconds)} · Đã tích {formatDuration(user.paid_seconds)} / 5 giờ</p>
                    </p>
                </div>
                <button
                    type="button"
                    onClick={() => setTopUpOpen(true)}
                    className="rounded-xl bg-white px-5 py-2.5 text-sm font-semibold text-sky-700 hover:bg-sky-50"
                >
                    + Nạp tiền
                </button>
            </div>

            {error && (
                <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>
            )}

            <Section title="Lịch đặt trước của tôi">
                {reservations.length === 0 ? (
                    <p className="text-sm text-slate-500">Chưa có lịch đặt nào.</p>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full min-w-[760px] text-left text-sm">
                            <thead className="text-xs uppercase tracking-wide text-slate-500">
                                <tr>
                                    <th className="py-2 pr-4">Trụ / Trạm</th>
                                    <th className="py-2 pr-4">Khung giờ</th>
                                    <th className="py-2 pr-4">Cọc</th>
                                    <th className="py-2 pr-4">Đã hoàn</th>
                                    <th className="py-2 pr-4">Trạng thái</th>
                                    <th className="py-2" />
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                                {reservations.map((reservation) => (
                                    <tr key={reservation.id}>
                                        <td className="py-2 pr-4">
                                            <p className="font-medium text-slate-800">{reservation.charger_code}</p>
                                            <p className="text-xs text-slate-500">{reservation.station_address}</p>
                                        </td>
                                        <td className="py-2 pr-4 text-slate-600">
                                            {formatDateTime(reservation.start_time)}
                                            <br />
                                            <span className="text-xs text-slate-400">
                                                đến {formatDateTime(reservation.end_time)}
                                            </span>
                                        </td>
                                        <td className="py-2 pr-4">{formatVnd(reservation.deposit_amount)}</td>
                                        <td className="py-2 pr-4">{formatVnd(reservation.refund_amount)}</td>
                                        <td className="py-2 pr-4">
                                            <StatusPill status={reservation.status} />
                                        </td>
                                        <td className="py-2 text-right">
                                            {reservation.status === 'booked' && (
                                                <button
                                                    type="button"
                                                    onClick={() => void cancelReservation(reservation)}
                                                    disabled={busyId === reservation.id}
                                                    className="rounded-lg border border-rose-300 px-3 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50 disabled:opacity-60"
                                                >
                                                    Huỷ
                                                </button>
                                            )}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </Section>

            <Section title="Phiên sạc của tôi">
                {sessions.length === 0 ? (
                    <p className="text-sm text-slate-500">Chưa có phiên sạc nào.</p>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full min-w-[640px] text-left text-sm">
                            <thead className="text-xs uppercase tracking-wide text-slate-500">
                                <tr>
                                    <th className="py-2 pr-4">Trụ / Trạm</th>
                                    <th className="py-2 pr-4">Bắt đầu</th>
                                    <th className="py-2 pr-4">Kết thúc</th>
                                    <th className="py-2 pr-4">Tổng tiền</th>
                                    <th className="py-2">Trạng thái</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                                {sessions.map((session) => (
                                    <tr key={session.id}>
                                        <td className="py-2 pr-4">
                                            <p className="font-medium text-slate-800">{session.charger_code}</p>
                                            <p className="text-xs text-slate-500">{session.station_address}</p>
                                        </td>
                                        <td className="py-2 pr-4 text-slate-600">{formatDateTime(session.start_time)}</td>
                                        <td className="py-2 pr-4 text-slate-600">{formatDateTime(session.end_time)}</td>
                                        <td className="py-2 pr-4 font-medium">{formatVnd(session.total_amount)}
                                            <p className="text-xs">{session.reason === 'fault' ? 'Miễn phí do sự cố' :
                                                'Thực trả ' + formatDuration(session.paid_seconds) + ' · Dùng thưởng ' + formatDuration(session.used_bonus) + ' · Nhận ' + formatDuration(session.earned_bonus)}</p></td>
                                        <td className="py-2">
                                            <StatusPill status={session.status} />
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </Section>

            <Section title="Lịch sử thanh toán">
                {payments.length === 0 ? (
                    <p className="text-sm text-slate-500">Chưa có giao dịch nào.</p>
                ) : (
                    <div className="overflow-x-auto">
                        <table className="w-full min-w-[600px] text-left text-sm">
                            <thead className="text-xs uppercase tracking-wide text-slate-500">
                                <tr>
                                    <th className="py-2 pr-4">Thời điểm</th>
                                    <th className="py-2 pr-4">Trụ / Trạm</th>
                                    <th className="py-2 pr-4">Phiên</th>
                                    <th className="py-2 text-right">Số tiền</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                                {payments.map((payment) => (
                                    <tr key={payment.id}>
                                        <td className="py-2 pr-4 text-slate-600">{formatDateTime(payment.paid_at)}</td>
                                        <td className="py-2 pr-4">
                                            <p className="font-medium text-slate-800">{describePayment(payment)}</p>
                                            <p className="text-xs text-slate-500">{payment.station_address ?? ''}</p>
                                        </td>
                                        <td className="py-2 pr-4 text-slate-500">{payment.session_id ?? '—'}</td>
                                        <td className="py-2 text-right font-medium">{formatVnd(payment.amount)}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </Section>

            <Section title="Đổi mật khẩu">
                <ChangePasswordForm />
            </Section>

            <TopUpDialog open={topUpOpen} onClose={() => setTopUpOpen(false)} />
        </div>
    )
}

function ChangePasswordForm() {
    const [currentPassword, setCurrentPassword] = useState('')
    const [newPassword, setNewPassword] = useState('')
    const [confirmPassword, setConfirmPassword] = useState('')
    const [busy, setBusy] = useState(false)
    const [error, setError] = useState<string | null>(null)
    const [message, setMessage] = useState<string | null>(null)

    const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault()
        setError(null)
        setMessage(null)

        if (newPassword.length < 6) {
            setError('Mật khẩu mới phải có ít nhất 6 ký tự.')
            return
        }
        if (newPassword !== confirmPassword) {
            setError('Xác nhận mật khẩu mới không khớp.')
            return
        }

        setBusy(true)
        try {
            await api('/auth/change-password', {
                method: 'POST',
                body: {
                    current_password: currentPassword,
                    new_password: newPassword,
                },
            })
            setMessage('Đổi mật khẩu thành công.')
            setCurrentPassword('')
            setNewPassword('')
            setConfirmPassword('')
        } catch (submitError) {
            setError(errorMessage(submitError))
        } finally {
            setBusy(false)
        }
    }

    return (
        <form className="max-w-md space-y-3" onSubmit={handleSubmit}>
            <label className="block text-sm font-medium text-slate-600">
                Mật khẩu hiện tại
                <input
                    type="password"
                    required
                    value={currentPassword}
                    onChange={(event) => setCurrentPassword(event.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
                />
            </label>
            <label className="block text-sm font-medium text-slate-600">
                Mật khẩu mới
                <input
                    type="password"
                    required
                    minLength={6}
                    value={newPassword}
                    onChange={(event) => setNewPassword(event.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
                />
            </label>
            <label className="block text-sm font-medium text-slate-600">
                Xác nhận mật khẩu mới
                <input
                    type="password"
                    required
                    minLength={6}
                    value={confirmPassword}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
                />
            </label>

            {error && <p className="text-sm text-rose-600">{error}</p>}
            {message && <p className="text-sm text-emerald-600">{message}</p>}

            <button
                type="submit"
                disabled={busy}
                className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold text-white hover:bg-sky-700 disabled:opacity-60"
            >
                {busy ? 'Đang cập nhật...' : 'Đổi mật khẩu'}
            </button>
        </form>
    )
}
