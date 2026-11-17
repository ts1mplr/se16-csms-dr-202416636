import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import { useToast } from '@/components/Toast'
import { Empty, ErrorBox, Loading } from '@/components/ui'
import { formatDateTime, formatDuration, formatKwh, formatMoney, transactionSeconds } from '@/lib/format'

type Filter = 'all' | 'active' | 'done'

export function AdminTransactions() {
  const qc = useQueryClient()
  const toast = useToast()
  const [filter, setFilter] = useState<Filter>('all')

  const tx = useQuery({
    queryKey: ['admin-transactions', filter],
    queryFn: () => api.transactions.list({ active: filter === 'all' ? undefined : filter === 'active' }),
    refetchInterval: 5000,
  })

  const stop = useMutation({
    mutationFn: (id: number) => api.transactions.stop(id),
    onSuccess: () => {
      toast.success('Đã dừng phiên sạc')
      qc.invalidateQueries({ queryKey: ['admin-transactions'] })
      qc.invalidateQueries({ queryKey: ['admin-stats'] })
    },
    onError: (err) => toast.error(errorMessage(err)),
  })

  return (
    <div>
      <div className="row gap">
        {(['all', 'active', 'done'] as const).map((f) => (
          <button key={f} className={`btn ${filter === f ? 'btn-primary' : 'btn-ghost'}`} onClick={() => setFilter(f)}>
            {{ all: 'Tất cả', active: 'Đang chạy', done: 'Đã kết thúc' }[f]}
          </button>
        ))}
      </div>

      {tx.isPending && <Loading />}
      {tx.isError && <ErrorBox error={tx.error} />}
      {tx.isSuccess && tx.data.length === 0 && <Empty>Không có giao dịch.</Empty>}
      {tx.isSuccess && tx.data.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Người dùng</th>
                <th>Trạm</th>
                <th>Bắt đầu</th>
                <th>Thời lượng</th>
                <th>Điện năng</th>
                <th>Thành tiền</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {tx.data.map((t) => (
                <tr key={t.transaction_id}>
                  <td>{t.transaction_id}</td>
                  <td>{t.username}</td>
                  <td>{t.station_name}</td>
                  <td>{formatDateTime(t.start_time)}</td>
                  <td>{formatDuration(transactionSeconds(t.start_time, t.end_time))}</td>
                  <td>{formatKwh(t.energy_consumed)}</td>
                  <td>{formatMoney(t.total_cost)}</td>
                  <td className="right">
                    {!t.end_time && (
                      <button
                        className="btn btn-ghost small danger"
                        disabled={stop.isPending}
                        onClick={() => confirm('Dừng phiên sạc này?') && stop.mutate(t.transaction_id)}
                      >
                        Dừng
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
