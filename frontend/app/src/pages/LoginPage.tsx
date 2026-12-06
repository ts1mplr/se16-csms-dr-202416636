import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { errorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'

export default function LoginPage() {
    const { login, user } = useAuth()
    const navigate = useNavigate()
    const [username, setUsername] = useState('')
    const [password, setPassword] = useState('')
    const [error, setError] = useState<string | null>(null)
    const [busy, setBusy] = useState(false)

    useEffect(() => {
        if (user) navigate('/', { replace: true })
    }, [user, navigate])

    const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault()
        setError(null)
        setBusy(true)
        try {
            await login(username.trim(), password)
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
                <h1 className="text-2xl font-bold text-slate-900">Đăng nhập</h1>
                <p className="mt-1 text-sm text-slate-500">
                    Dùng tài khoản để đặt trước và thanh toán bằng ví giả lập.
                </p>

                <form className="mt-6 space-y-4" onSubmit={handleSubmit}>
                    <label className="block text-sm font-medium text-slate-600">
                        Tên đăng nhập
                        <input
                            value={username}
                            onChange={(event) => setUsername(event.target.value)}
                            required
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
                            autoComplete="current-password"
                            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-sky-500 focus:outline-none"
                        />
                    </label>

                    {error && <p className="text-sm text-rose-600">{error}</p>}

                    <button
                        type="submit"
                        disabled={busy}
                        className="w-full rounded-lg bg-sky-600 px-4 py-2.5 font-semibold text-white hover:bg-sky-700 disabled:opacity-60"
                    >
                        {busy ? 'Đang đăng nhập...' : 'Đăng nhập'}
                    </button>
                </form>

                <p className="mt-4 text-sm text-slate-500">
                    Chưa có tài khoản?{' '}
                    <Link to="/register" className="font-medium text-sky-600">
                        Đăng ký ngay
                    </Link>
                </p>
                <p className="mt-2 rounded-lg bg-slate-50 p-3 text-xs text-slate-500">
                    Tài khoản seed: <span className="font-medium">admin / admin123</span> ·{' '}
                    <span className="font-medium">user / user123</span>
                </p>
            </div>
        </div>
    )
}
