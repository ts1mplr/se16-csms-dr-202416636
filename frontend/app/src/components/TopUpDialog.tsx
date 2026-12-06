import { useState } from 'react'
import type { FormEvent } from 'react'
import { errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { formatVnd } from '../lib/format'

interface Props {
    open: boolean
    onClose: () => void
}

const PRESETS = [50000, 100000, 500000, 1000000]

export default function TopUpDialog({ open, onClose }: Props) {
    const { topUp } = useAuth()
    const [amount, setAmount] = useState('100000')
    const [busy, setBusy] = useState(false)
    const [message, setMessage] = useState<string | null>(null)
    const [error, setError] = useState<string | null>(null)

    if (!open) return null

    const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault()
        const value = Number(amount)
        if (!Number.isInteger(value) || value <= 0) {
            setError('Số tiền nạp phải là số nguyên lớn hơn 0.')
            return
        }
        setBusy(true)
        setError(null)
        setMessage(null)
        try {
            await topUp(value)
            setMessage(`Đã nạp ${formatVnd(value)} vào ví giả lập.`)
        } catch (submitError) {
            setError(errorMessage(submitError))
        } finally {
            setBusy(false)
        }
    }

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
            <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
                <div className="flex items-start justify-between">
                    <h2 className="text-lg font-semibold">Nạp tiền ví giả lập</h2>
                    <button
                        type="button"
                        onClick={onClose}
                        className="rounded-md px-2 py-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                        aria-label="Đóng"
                    >
                        ✕
                    </button>
                </div>

                <form className="mt-4 space-y-4" onSubmit={handleSubmit}>
                    <div className="grid grid-cols-2 gap-2">
                        {PRESETS.map((preset) => (
                            <button
                                key={preset}
                                type="button"
                                onClick={() => setAmount(String(preset))}
                                className={`rounded-lg border px-3 py-2 text-sm font-medium transition ${Number(amount) === preset
                                        ? 'border-sky-500 bg-sky-50 text-sky-700'
                                        : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
                                    }`}
                            >
                                {formatVnd(preset)}
                            </button>
                        ))}
                    </div>

                    <label className="block text-sm font-medium text-slate-600">
                        Số tiền (VND)
                        <input
                            type="number"
                            min={1}
                            step={1}
                            value={amount}
                            onChange={(event) => setAmount(event.target.value)}
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-base focus:border-sky-500 focus:outline-none"
                        />
                    </label>

                    {error && <p className="text-sm text-rose-600">{error}</p>}
                    {message && <p className="text-sm text-emerald-600">{message}</p>}

                    <div className="flex justify-end gap-2">
                        <button
                            type="button"
                            onClick={onClose}
                            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                        >
                            Đóng
                        </button>
                        <button
                            type="submit"
                            disabled={busy}
                            className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold text-white hover:bg-sky-700 disabled:opacity-60"
                        >
                            {busy ? 'Đang nạp...' : 'Nạp tiền'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    )
}
