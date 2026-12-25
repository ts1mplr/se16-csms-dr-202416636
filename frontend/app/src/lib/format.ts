const vndFormatter = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0 })

export function formatVnd(value: number | string | null | undefined): string {
    if (value === null || value === undefined) return '—'
    return `${vndFormatter.format(Number(value))} ₫`
}

export function formatDateTime(iso: string | null | undefined, includeSeconds = false): string {
    if (!iso) return '—'
    return new Date(iso).toLocaleString('vi-VN', {
        hour: '2-digit',
        minute: '2-digit',
        second: includeSeconds ? '2-digit' : undefined,
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
    })
}

export function formatTime(iso: string | null | undefined): string {
    if (!iso) return '—'
    return new Date(iso).toLocaleString('vi-VN', {
        hour: '2-digit',
        minute: '2-digit',
        day: '2-digit',
        month: '2-digit',
    })
}

export function formatDuration(totalSeconds: number): string {
    const seconds = Math.max(0, Math.floor(totalSeconds))
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    const secs = seconds % 60
    return [hours ? hours + ' giờ' : '', minutes ? minutes + ' phút' : '', secs || !seconds ? secs + ' giây' : ''].filter(Boolean).join(' ')
}

/** Giá trị cho input type="datetime-local" theo giờ địa phương. */
export function toDateTimeInputValue(date: Date): string {
    const pad = (value: number) => String(value).padStart(2, '0')
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export const RESERVATION_STATUS_LABEL: Record<string, string> = {
    booked: 'Đang giữ chỗ',
    closed: 'Đã đóng',
    cancelled: 'Đã hủy',
    no_show: 'Không đến sạc (mất cọc)',
    fault: 'Sự cố',
}

export function reservationStatusLabel(status: string): string {
    return RESERVATION_STATUS_LABEL[status] ?? status
}

export function nextBookingWindow(reservations: { start_time: string; end_time: string }[], now = Date.now()) {
    let start = roundUpToNextHalfHour(new Date(now + 3600000)).getTime()
    let end = start + 3600000
    const sorted = [...reservations].sort(
        (a, b) => Date.parse(a.start_time) - Date.parse(b.start_time),
    )
    for (const reservation of sorted) {
        const nextStart = Date.parse(reservation.start_time)
        const nextEnd = Date.parse(reservation.end_time)
        if (nextEnd <= start) continue
        if (nextStart >= start + 900000) {
            end = Math.min(start + 3600000, nextStart)
            break
        }
        start = Math.ceil(nextEnd / 60000) * 60000
        end = start + 3600000
    }
    return { start: new Date(start), end: new Date(Math.floor(end / 60000) * 60000) }
}

export function roundUpToNextHalfHour(date: Date): Date {
    const result = new Date(date)
    result.setSeconds(0, 0)
    const minutes = result.getMinutes()
    result.setMinutes(minutes < 30 ? 30 : 60)
    return result
}
