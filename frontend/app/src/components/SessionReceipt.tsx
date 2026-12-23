import type { SessionInfo } from '../api/types'
import { formatDateTime, formatDuration, formatVnd } from '../lib/format'
import Modal from './Modal'

export default function SessionReceipt({ session, onClose }: { session: SessionInfo; onClose: () => void }) {
    const duration = session.end_time ? formatDuration((Date.parse(session.end_time) - Date.parse(session.start_time)) / 1000) : 'Đang sạc'
    const settled = session.status === "completed"
    const reasons: Record<string, string> = { manual: 'Tài xế kết thúc', funds: 'Hết nguồn chi trả', handover: 'Đến giờ bàn giao', fault: 'Sự cố – miễn phí và bảo toàn thưởng' }
    const rows = [
        ['Phiên', '#' + session.id], ['Trụ', session.charger_code ?? '—'],
        ['Bắt đầu', formatDateTime(session.start_time, true)], ['Kết thúc', formatDateTime(session.end_time, true)],
        ['Thời lượng', duration], ['Đơn giá', formatVnd(session.price_per_hour) + '/giờ'],
        ['Thời gian thực trả', settled ? formatDuration(session.paid_seconds) : 'Chưa quyết toán'], ['Thưởng đã dùng', settled ? formatDuration(session.used_bonus) : 'Chưa quyết toán'],
        ['Tổng phí', session.status === 'completed' ? formatVnd(session.total_amount) : 'Chưa quyết toán'],
        ['Cọc đã thu', formatVnd(session.deposit_amount)], ['Thu thêm từ ví', formatVnd(session.additional_charge)],
        ['Tiền hoàn', settled ? formatVnd(session.refund_amount) : 'Chưa quyết toán'],
        ['Thưởng nhận', settled ? formatDuration(session.earned_bonus) : 'Chưa quyết toán'],
        ['Lý do', session.reason ? reasons[session.reason] ?? session.reason : 'Đang sạc'],
        ...(settled ? [['Quyết toán lúc', formatDateTime(session.processed_at, true)]] : [['Giờ dừng dự kiến', formatDateTime(session.deadline)]]),
    ]
    return <Modal title={session.status === 'completed' ? 'Hóa đơn phiên sạc' : 'Chi tiết phiên sạc'} onClose={onClose}>
        <dl className="mt-4 space-y-2 text-sm">
            {rows.map(([label, value]) => <div key={label} className="flex justify-between gap-4 border-b border-slate-100 pb-1">
                <dt className="text-slate-500">{label}</dt><dd className="text-right font-medium">{value}</dd>
            </div>)}
        </dl>
        <button type="button" onClick={onClose} className="mt-5 w-full rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold text-white">Đóng</button>
    </Modal>
}
