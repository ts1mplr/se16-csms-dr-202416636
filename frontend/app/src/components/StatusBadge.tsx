import type { ChargerStatus } from '../api/types'

const STYLES: Record<ChargerStatus, { label: string; className: string }> = {
    available: {
        label: 'Sẵn sàng',
        className: 'border-emerald-200 bg-emerald-100 text-emerald-700',
    },
    charging: {
        label: 'Đang sạc',
        className: 'border-amber-200 bg-amber-100 text-amber-700',
    },
    offline: {
        label: 'Bảo trì',
        className: 'border-slate-300 bg-slate-200 text-slate-600',
    },
}

interface Props {
    status: ChargerStatus
    reserved?: boolean
}

export default function StatusBadge({ status, reserved = false }: Props) {
    if (reserved && status !== 'offline' && status !== 'charging') {
        return (
            <span className="inline-flex items-center rounded-full border border-sky-200 bg-sky-100 px-2.5 py-0.5 text-xs font-medium text-sky-700">
                Đang giữ chỗ
            </span>
        )
    }
    const style = STYLES[status]
    return (
        <span
            className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${style.className}`}
        >
            {style.label}
        </span>
    )
}
