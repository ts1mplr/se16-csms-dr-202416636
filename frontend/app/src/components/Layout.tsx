import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/api'
import { useAuth } from '@/auth/AuthContext'
import { formatMoney } from '@/lib/format'

export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const active = useQuery({
    queryKey: ['active-transaction'],
    queryFn: api.transactions.active,
    enabled: !!user,
    refetchInterval: 5000,
  })

  const link = ({ isActive }: { isActive: boolean }) => (isActive ? 'nav-link active' : 'nav-link')

  return (
    <div className="app">
      <header className="topbar">
        <NavLink to="/" className="brand">
          ⚡ CSMS
        </NavLink>
        <nav className="nav">
          <NavLink to="/" end className={link}>
            Trạm sạc
          </NavLink>
          {user && (
            <>
              <NavLink to="/charging" className={link}>
                Phiên sạc
                {active.data && <span className="dot" title="Đang sạc" />}
              </NavLink>
              <NavLink to="/history" className={link}>
                Lịch sử
              </NavLink>
              <NavLink to="/wallet" className={link}>
                Ví
              </NavLink>
              {user.is_admin && (
                <NavLink to="/admin" className={link}>
                  Quản trị
                </NavLink>
              )}
            </>
          )}
        </nav>
        <div className="topbar-right">
          {user ? (
            <>
              <NavLink to="/wallet" className="chip">
                {formatMoney(user.balance)}
              </NavLink>
              <span className="username">{user.username}</span>
              <button
                className="btn btn-ghost"
                onClick={async () => {
                  await logout()
                  navigate('/')
                }}
              >
                Đăng xuất
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className="btn btn-ghost">
                Đăng nhập
              </NavLink>
              <NavLink to="/register" className="btn btn-primary">
                Đăng ký
              </NavLink>
            </>
          )}
        </div>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
