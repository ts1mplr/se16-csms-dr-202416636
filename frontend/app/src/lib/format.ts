const vnd = new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND', maximumFractionDigits: 0 })

export const formatMoney = (value: number | null | undefined) => (value == null ? '—' : vnd.format(value))

export const formatKwh = (value: number | null | undefined) =>
  value == null ? '—' : `${value.toLocaleString('vi-VN', { maximumFractionDigits: 3 })} kWh`

export const formatDateTime = (iso: string | null | undefined) =>
  iso
    ? new Date(iso).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'medium' })
    : '—'

export function formatDuration(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(h)}:${pad(m)}:${pad(sec)}`
}

export function transactionSeconds(start: string, end: string | null, nowMs = Date.now()): number {
  const endMs = end ? new Date(end).getTime() : nowMs
  return (endMs - new Date(start).getTime()) / 1000
}
