const vndFormatter = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0 })

export function formatVnd(value: number | string | null | undefined): string {
    if (value === null || value === undefined) return '—'
    return `${vndFormatter.format(Number(value))} ₫`
}

export function formatDateTime(iso: string | null | undefined): string {
    if (!iso) return '—'
    return new Date(iso).toLocaleString('vi-VN', {
        hour: '2-digit',
        minute: '2-digit',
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
    return [hours, minutes, secs].map((part) => String(part).padStart(2, '0')).join(':')
}

/** Giá trị cho input type="datetime-local" theo giờ địa phương. */
export function toDateTimeInputValue(date: Date): string {
    const pad = (value: number) => String(value).padStart(2, '0')
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function roundUpToNextHalfHour(date: Date): Date {
    const result = new Date(date)
    result.setSeconds(0, 0)
    const minutes = result.getMinutes()
    const add = minutes === 0 ? 30 : 60 - minutes
    result.setMinutes(minutes + add)
    return result
}
