import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/api'
import type { Transaction } from '@/api/types'
import { errorMessage } from '@/api/client'
import { useToast } from '@/components/Toast'
import { ErrorBox, Loading } from '@/components/ui'
import { formatDateTime, formatDuration, formatKwh, formatMoney, transactionSeconds } from '@/lib/format'

function Summary({ tx }: { tx: Transaction }) {
  return (
    <div className="card summary">
      <h2>✅ Phiên sạc đã kết thúc</h2>
      <p className="muted">{tx.station_name}</p>
      <dl className="stats">
        <div>
          <dt>Thời gian</dt>
          <dd>{formatDuration(transactionSeconds(tx.start_time, tx.end_time))}</dd>
        </div>
        <div>
          <dt>Điện năng</dt>
          <dd>{formatKwh(tx.energy_consumed)}</dd>
        </div>
        <div>
          <dt>Thành tiền</dt>
          <dd>{formatMoney(tx.total_cost)}</dd>
        </div>
      </dl>
      <div className="row gap">
        <Link className="btn btn-primary" to="/">
          Tìm trạm khác
        </Link>
        <Link className="btn btn-ghost" to="/history">
          Xem lịch sử
        </Link>
      </div>
    </div>
  )
}

export function ChargingPage() {
  const qc = useQueryClient()
  const toast = useToast()
  const [finished, setFinished] = useState<Transaction | null>(null)

  const active = useQuery({
    queryKey: ['active-transaction'],
    queryFn: api.transactions.active,
    refetchInterval: 1000,
  })

  const stop = useMutation({
    mutationFn: (id: number) => api.transactions.stop(id),
    onSuccess: async (tx) => {
      setFinished(tx)
      await Promise.all([
        qc.invalidateQueries({ queryKey: ['active-transaction'] }),
        qc.invalidateQueries({ queryKey: ['me'] }),
        qc.invalidateQueries({ queryKey: ['history'] }),
        qc.invalidateQueries({ queryKey: ['stations'] }),
      ])
    },
    onError: (err) => toast.error(errorMessage(err)),
  })

  if (finished) return <div className="page narrow"><Summary tx={finished} /></div>
  if (active.isPending) return <Loading />
  if (active.isError) return <div className="page"><ErrorBox error={active.error} /></div>

  const tx = active.data
  if (!tx) {
    return (
      <div className="page narrow">
        <div className="card center">
          <h2>Bạn chưa có phiên sạc nào</h2>
          <p className="muted">Chọn một trạm còn súng trống để bắt đầu sạc.</p>
          <Link className="btn btn-primary" to="/">
            Tìm trạm sạc
          </Link>
        </div>
      </div>
    )
  }

  const now = tx.server_time ? new Date(tx.server_time).getTime() : Date.now()

  return (
    <div className="page narrow">
      <div className="card charging">
        <div className="pulse">⚡</div>
        <h2>Đang sạc…</h2>
        <p className="muted">
          <Link to={`/stations/${tx.station_id}`}>{tx.station_name}</Link> · bắt đầu {formatDateTime(tx.start_time)}
        </p>
        <div className="timer">{formatDuration(transactionSeconds(tx.start_time, null, now))}</div>
        <dl className="stats">
          <div>
            <dt>Điện năng</dt>
            <dd>{formatKwh(tx.estimated_energy)}</dd>
          </div>
          <div>
            <dt>Đơn giá</dt>
            <dd>{formatMoney(tx.price_per_kwh)}/kWh</dd>
          </div>
          <div>
            <dt>Tạm tính</dt>
            <dd>{formatMoney(tx.estimated_cost)}</dd>
          </div>
        </dl>
        <button
          className="btn btn-danger btn-block"
          disabled={stop.isPending}
          onClick={() => stop.mutate(tx.transaction_id)}
        >
          {stop.isPending ? 'Đang kết thúc…' : '⏹ Dừng sạc & thanh toán'}
        </button>
      </div>
    </div>
  )
}
