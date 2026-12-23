import type { Payment } from '../api/types'

const kinds: Record<string, string> = {
    topup: 'Nạp ví', charge: 'Phí sạc', deposit: 'Đặt cọc', refund: 'Hoàn cọc', opening: 'Số dư ví ban đầu',
}
const states: Record<string, string> = {
    success: 'Thành công', failed: 'Thất bại', pending: 'Đang chờ', cancelled: 'Đã hủy',
}

export function describePayment(payment: Payment) {
    return [kinds[payment.kind], states[payment.status], payment.external_ref,
        payment.reservation_id && 'Lịch #' + payment.reservation_id].filter(Boolean).join(' · ')
}
