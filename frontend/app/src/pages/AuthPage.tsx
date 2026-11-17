import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '@/auth/AuthContext'
import { errorMessage } from '@/api/client'
import { Field } from '@/components/ui'

export function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as { from?: string } | null)?.from ?? '/'

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to={from} replace />

  const isRegister = mode === 'register'

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    if (isRegister && password !== confirm) {
      setError('Mật khẩu nhập lại không khớp')
      return
    }
    setBusy(true)
    try {
      await (isRegister ? register : login)(username.trim(), password)
      navigate(from, { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth-wrap">
      <form className="card auth-card" onSubmit={onSubmit}>
        <h2>{isRegister ? 'Tạo tài khoản' : 'Đăng nhập'}</h2>
        {error && <div className="alert alert-error">{error}</div>}
        <Field label="Tên đăng nhập" hint={isRegister ? '3–50 ký tự: chữ, số, _ . -' : undefined}>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            minLength={3}
            maxLength={50}
            autoComplete="username"
            autoFocus
          />
        </Field>
        <Field label="Mật khẩu" hint={isRegister ? 'Tối thiểu 8 ký tự' : undefined}>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={isRegister ? 8 : 1}
            autoComplete={isRegister ? 'new-password' : 'current-password'}
          />
        </Field>
        {isRegister && (
          <Field label="Nhập lại mật khẩu">
            <input
              type="password"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              required
              autoComplete="new-password"
            />
          </Field>
        )}
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? 'Đang xử lý…' : isRegister ? 'Đăng ký' : 'Đăng nhập'}
        </button>
        <p className="muted center">
          {isRegister ? (
            <>
              Đã có tài khoản? <Link to="/login">Đăng nhập</Link>
            </>
          ) : (
            <>
              Chưa có tài khoản? <Link to="/register">Đăng ký</Link>
            </>
          )}
        </p>
      </form>
    </div>
  )
}
