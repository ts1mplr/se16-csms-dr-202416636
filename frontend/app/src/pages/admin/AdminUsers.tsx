import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import type { User } from '@/api/types'
import { useAuth } from '@/auth/AuthContext'
import { useToast } from '@/components/Toast'
import { ErrorBox, Field, Loading, Modal } from '@/components/ui'
import { formatMoney } from '@/lib/format'

function TopupModal({ user, onClose }: { user: User; onClose: () => void }) {
  const qc = useQueryClient()
  const toast = useToast()
  const [amount, setAmount] = useState('100000')

  const topup = useMutation({
    mutationFn: () => api.users.topupUser(user.user_id, Number(amount)),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['admin-users'] })
      toast.success(`Đã nạp tiền cho ${user.username}`)
      onClose()
    },
    onError: (err) => toast.error(errorMessage(err)),
  })

  return (
    <Modal title={`Nạp tiền cho ${user.username}`} onClose={onClose}>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault()
          topup.mutate()
        }}
      >
        <Field label="Số tiền (VND)">
          <input type="number" min={1000} max={100_000_000} step={1000} value={amount} onChange={(e) => setAmount(e.target.value)} required />
        </Field>
        <div className="row gap end">
          <button type="button" className="btn btn-ghost" onClick={onClose}>
            Huỷ
          </button>
          <button className="btn btn-primary" disabled={topup.isPending}>
            Nạp tiền
          </button>
        </div>
      </form>
    </Modal>
  )
}

export function AdminUsers() {
  const { user: me } = useAuth()
  const qc = useQueryClient()
  const toast = useToast()
  const [target, setTarget] = useState<User | null>(null)

  const users = useQuery({ queryKey: ['admin-users'], queryFn: api.users.list })

  const toggleAdmin = useMutation({
    mutationFn: (u: User) => api.users.setAdmin(u.user_id, !u.is_admin),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin-users'] }),
    onError: (err) => toast.error(errorMessage(err)),
  })

  if (users.isPending) return <Loading />
  if (users.isError) return <ErrorBox error={users.error} />

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Tên đăng nhập</th>
            <th>Số dư</th>
            <th>Quyền</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {users.data.map((u) => (
            <tr key={u.user_id}>
              <td>{u.user_id}</td>
              <td>{u.username}</td>
              <td>{formatMoney(u.balance)}</td>
              <td>{u.is_admin ? <span className="badge badge-charging">Admin</span> : 'Người dùng'}</td>
              <td className="right">
                <button className="btn btn-ghost small" onClick={() => setTarget(u)}>
                  Nạp tiền
                </button>
                <button
                  className="btn btn-ghost small"
                  disabled={u.user_id === me?.user_id || toggleAdmin.isPending}
                  onClick={() => toggleAdmin.mutate(u)}
                >
                  {u.is_admin ? 'Gỡ admin' : 'Cấp admin'}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {target && <TopupModal user={target} onClose={() => setTarget(null)} />}
    </div>
  )
}
