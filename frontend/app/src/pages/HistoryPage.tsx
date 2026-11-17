import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/api'
import { Empty, ErrorBox, Loading } from '@/components/ui'
import { formatDateTime, formatDuration, formatKwh, formatMoney, transactionSeconds } from '@/lib/format'

export function HistoryPage() {
  const history = useQuery({ queryKey: ['history'], queryFn: api.transactions.mine })

  if (history.isPending) return <Loading />
  if (history.isError) return <div className="page"><ErrorBox error={history.error} /></div>

  const rows = history.data
  const total = rows.reduce((sum, t) => sum + (t.total_cost ?? 0), 0)

  return (
    <div className="page">
      <h1>Lịch sử sạc</h1>
      {rows.length === 0 ? (
        <Empty>
          Chưa có phiên sạc nào. <Link to="/">Tìm trạm sạc</Link>
        </Empty>
      ) : (
        <>
          <p className="muted">
            {rows.length} phiên · tổng chi {formatMoney(total)}
          </p>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Trạm</th>
                  <th>Bắt đầu</th>
                  <th>Thời lượng</th>
                  <th>Điện năng</th>
                  <th>Thành tiền</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((t) => (
                  <tr key={t.transaction_id}>
                    <td>
                      <Link to={`/stations/${t.station_id}`}>{t.station_name}</Link>
                    </td>
                    <td>{formatDateTime(t.start_time)}</td>
                    <td>{formatDuration(transactionSeconds(t.start_time, t.end_time))}</td>
                    <td>{formatKwh(t.energy_consumed)}</td>
                    <td>{t.end_time ? formatMoney(t.total_cost) : <Link to="/charging">Đang sạc…</Link>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
