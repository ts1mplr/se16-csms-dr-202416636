import { Link, useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/api'
import { ApiError, errorMessage } from '@/api/client'
import { useAuth } from '@/auth/AuthContext'
import { ConnectorBadge, ErrorBox, Loading } from '@/components/ui'
import { StationMap } from '@/components/StationMap'
import { useToast } from '@/components/Toast'
import { formatMoney } from '@/lib/format'

export function StationDetailPage() {
  const id = Number(useParams().id)
  const { user } = useAuth()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const toast = useToast()

  const station = useQuery({
    queryKey: ['station', id],
    queryFn: () => api.stations.get(id),
    refetchInterval: 5000,
    enabled: Number.isFinite(id),
  })

  const active = useQuery({
    queryKey: ['active-transaction'],
    queryFn: api.transactions.active,
    enabled: !!user,
  })

  const start = useMutation({
    mutationFn: (connectorId: number) => api.transactions.start(connectorId),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['active-transaction'] })
      qc.invalidateQueries({ queryKey: ['stations'] })
      navigate('/charging')
    },
    onError: (err) => {
      toast.error(errorMessage(err))
      qc.invalidateQueries({ queryKey: ['station', id] })
    },
  })

  if (station.isPending) return <Loading />
  if (station.isError) {
    return (
      <div className="page">
        <ErrorBox error={station.error} />
        {station.error instanceof ApiError && station.error.status === 404 && (
          <Link to="/">← Về danh sách trạm</Link>
        )}
      </div>
    )
  }

  const s = station.data
  const hasActive = !!active.data

  return (
    <div className="page">
      <Link to="/" className="muted">
        ← Danh sách trạm
      </Link>
      <h1>{s.station_name}</h1>
      <p className="muted">{s.location_name}</p>

      {hasActive && (
        <div className="alert alert-info">
          Bạn đang có một phiên sạc. <Link to="/charging">Xem phiên sạc</Link>
        </div>
      )}

      <div className="grid-2">
        <div>
          <h3>Súng sạc ({s.connectors.length})</h3>
          {s.connectors.length === 0 && <p className="muted">Trạm chưa có súng sạc.</p>}
          <div className="connector-list">
            {s.connectors.map((c, i) => (
              <div key={c.connector_id} className="card connector">
                <div className="row between">
                  <strong>Súng #{i + 1}</strong>
                  <ConnectorBadge status={c.status} />
                </div>
                <div className="muted">{formatMoney(c.price_per_kwh)} / kWh</div>
                {!user ? (
                  c.status === 'Available' && (
                    <Link className="btn btn-primary" to="/login" state={{ from: `/stations/${s.station_id}` }}>
                      Đăng nhập để sạc
                    </Link>
                  )
                ) : (
                  <button
                    className="btn btn-primary"
                    disabled={c.status !== 'Available' || hasActive || start.isPending}
                    onClick={() => start.mutate(c.connector_id)}
                  >
                    {start.isPending && start.variables === c.connector_id ? 'Đang khởi động…' : '⚡ Bắt đầu sạc'}
                  </button>
                )}
              </div>
            ))}
          </div>
          {user && user.balance <= 0 && (
            <div className="alert alert-warn">
              Số dư của bạn là {formatMoney(user.balance)}. <Link to="/wallet">Nạp tiền</Link> để bắt đầu sạc.
            </div>
          )}
        </div>
        <div className="card map-card">
          <StationMap stations={[s]} height={320} link={false} />
        </div>
      </div>
    </div>
  )
}
