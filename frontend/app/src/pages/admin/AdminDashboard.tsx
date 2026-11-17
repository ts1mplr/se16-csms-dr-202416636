import { useQuery } from '@tanstack/react-query'
import { api } from '@/api'
import { ErrorBox, Loading } from '@/components/ui'
import { formatKwh, formatMoney } from '@/lib/format'

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="card stat">
      <div className="muted">{label}</div>
      <div className="stat-value">{value}</div>
    </div>
  )
}

export function AdminDashboard() {
  const stats = useQuery({ queryKey: ['admin-stats'], queryFn: api.admin.stats, refetchInterval: 10_000 })

  if (stats.isPending) return <Loading />
  if (stats.isError) return <ErrorBox error={stats.error} />

  const s = stats.data
  return (
    <div className="stat-grid">
      <Stat label="Người dùng" value={s.total_users} />
      <Stat label="Trạm sạc" value={s.total_stations} />
      <Stat label="Súng sẵn sàng" value={s.connectors_by_status.Available} />
      <Stat label="Súng đang sạc" value={s.connectors_by_status.Charging} />
      <Stat label="Súng bảo trì" value={s.connectors_by_status.Maintenance} />
      <Stat label="Tổng giao dịch" value={s.total_transactions} />
      <Stat label="Phiên đang chạy" value={s.active_transactions} />
      <Stat label="Điện năng đã bán" value={formatKwh(s.total_energy_kwh)} />
      <Stat label="Doanh thu" value={formatMoney(s.total_revenue)} />
    </div>
  )
}
