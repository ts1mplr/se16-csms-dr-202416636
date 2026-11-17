import { NavLink, Outlet } from 'react-router-dom'

const tabs = [
  { to: '/admin', label: 'Tổng quan', end: true },
  { to: '/admin/stations', label: 'Trạm & súng sạc' },
  { to: '/admin/users', label: 'Người dùng' },
  { to: '/admin/transactions', label: 'Giao dịch' },
]

export function AdminLayout() {
  return (
    <div className="page">
      <h1>Quản trị</h1>
      <div className="tabs">
        {tabs.map((t) => (
          <NavLink key={t.to} to={t.to} end={t.end} className={({ isActive }) => (isActive ? 'tab active' : 'tab')}>
            {t.label}
          </NavLink>
        ))}
      </div>
      <Outlet />
    </div>
  )
}
