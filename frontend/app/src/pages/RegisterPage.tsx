import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'

export default function RegisterPage() {
    const { register, user } = useAuth()
    const navigate = useNavigate()
    const [username, setUsername] = useState('')
    const [password, setPassword] = useState('')
    const [confirm, setConfirm] = useState('')
    const [error, setError] = useState<string | null>(null)
    const [busy, setBusy] = useState(false)

    useEffect(() => {
        if (user) navigate('/', { replace: true })
    }, [user, navigate])

    const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault()
        setError(null)

        if (username.trim().length < 3) {
            setError('Tên đăng nhập phải có ít nhất 3 ký tự.')
            return
        }
        if (password.length < 6) {
            setError('Mật khẩu phải có ít nhất 6 ký tự.')
            return
        }
        if (password !== confirm) {
            setError('Mật khẩu xác nhận không khớp.')
            return
        }

        setBusy(true)
        try {
            await register(username.trim(), password)
            navigate('/', { replace: true })
        } catch (submitError) {
            setError(errorMessage(submitError))
        } finally {
            setBusy(false)
        }
    }

    return (
        <div className="mx-auto mt-10 w-full max-w-md px-4">
            <div className="rounded-2xl bg-white p-8 shadow">
                <h1 className="text-2xl font-bold text-slate-900">Đăng ký</h1>
                <p className="mt-1 text-sm text-slate-500">
                    Tạo tài khoản mới với ví giả lập (số dư ban đầu 0 ₫).
                </p>

                <form className="mt-6 space-y-4" onSubmit={handleSubmit}>
                    <label className="block text-sm font-medium text-slate-600">
                        Tên đăng nhập
                        <input
                            value={username}
                            onChange={(event) => setUsername(event.target.value)}
                            required
                            minLength={3}
                            autoComplete="username"
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-sky-500 focus:outline-none"
                        />
                    </label>
                    <label className="block text-sm font-medium text-slate-600">
                        Mật khẩu
                        <input
                            type="password"
                            value={password}
                            onChange={(event) => setPassword(event.target.value)}
                            required
                            minLength={6}
                            autoComplete="new-password"
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-sky-500 focus:outline-none"
                        />
                    </label>
                    <label className="block text-sm font-medium text-slate-600">
                        Xác nhận mật khẩu
                        <input
                            type="password"
                            value={confirm}
                            onChange={(event) => setConfirm(event.target.value)}
                            required
                            autoComplete="new-password"
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-sky-500 focus:outline-none"
                        />
                    </label>

                    {error && <p className="text-sm text-rose-600">{error}</p>}

                    <button
                        type="submit"
                        disabled={busy}
                        className="w-full rounded-lg bg-sky-600 px-4 py-2.5 font-semibold text-white hover:bg-sky-700 disabled:opacity-60"
                    >
                        {busy ? 'Đang tạo tài khoản...' : 'Tạo tài khoản'}
                    </button>
                </form>

                <p className="mt-4 text-sm text-slate-500">
                    Đã có tài khoản?{' '}
                    <Link to="/login" className="font-medium text-sky-600">
                        Đăng nhập
                    </Link>
                </p>
            </div>
        </div>
    )
}
