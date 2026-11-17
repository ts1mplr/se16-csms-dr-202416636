import { useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import { useAuth } from '@/auth/AuthContext'
import { useToast } from '@/components/Toast'
import { Field } from '@/components/ui'
import { formatMoney } from '@/lib/format'

const PRESETS = [50_000, 100_000, 200_000, 500_000]

export function WalletPage() {
  const { user } = useAuth()
  const qc = useQueryClient()
  const toast = useToast()
  const [amount, setAmount] = useState('')

  const topup = useMutation({
    mutationFn: (value: number) => api.users.topup(value),
    onSuccess: async (u) => {
      qc.setQueryData(['me'], u)
      setAmount('')
      toast.success('Nạp tiền thành công')
    },
    onError: (err) => toast.error(errorMessage(err)),
  })

  if (!user) return null

  function submit(e: FormEvent) {
    e.preventDefault()
    const value = Number(amount)
    if (value > 0) topup.mutate(value)
  }

  return (
    <div className="page narrow">
      <h1>Ví của tôi</h1>
      <div className="card center">
        <div className="muted">Số dư hiện tại</div>
        <div className="balance">{formatMoney(user.balance)}</div>
      </div>

      <form className="card" onSubmit={submit}>
        <h3>Nạp tiền (mô phỏng)</h3>
        <div className="row gap wrap">
          {PRESETS.map((p) => (
            <button type="button" key={p} className="btn btn-ghost" onClick={() => setAmount(String(p))}>
              {formatMoney(p)}
            </button>
          ))}
        </div>
        <Field label="Số tiền (VND)" hint="Tối đa 100.000.000 mỗi lần">
          <input
            type="number"
            min={1000}
            max={100_000_000}
            step={1000}
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            required
          />
        </Field>
        <button className="btn btn-primary" disabled={topup.isPending || !(Number(amount) > 0)}>
          {topup.isPending ? 'Đang nạp…' : 'Nạp tiền'}
        </button>
      </form>
    </div>
  )
}
