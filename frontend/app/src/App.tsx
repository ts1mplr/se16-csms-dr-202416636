import { Link, Route, Routes } from 'react-router-dom'
import { Layout } from '@/components/Layout'
import { ProtectedRoute } from '@/components/ProtectedRoute'
import { AuthPage } from '@/pages/AuthPage'
import { ChargingPage } from '@/pages/ChargingPage'
import { HistoryPage } from '@/pages/HistoryPage'
import { StationDetailPage } from '@/pages/StationDetailPage'
import { StationsPage } from '@/pages/StationsPage'
import { WalletPage } from '@/pages/WalletPage'
import { AdminDashboard } from '@/pages/admin/AdminDashboard'
import { AdminLayout } from '@/pages/admin/AdminLayout'
import { AdminStations } from '@/pages/admin/AdminStations'
import { AdminTransactions } from '@/pages/admin/AdminTransactions'
import { AdminUsers } from '@/pages/admin/AdminUsers'

function NotFound() {
  return (
    <div className="page narrow center">
      <h1>404</h1>
      <p className="muted">Không tìm thấy trang.</p>
      <Link to="/">Về trang chủ</Link>
    </div>
  )
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<StationsPage />} />
        <Route path="stations/:id" element={<StationDetailPage />} />
        <Route path="login" element={<AuthPage mode="login" />} />
        <Route path="register" element={<AuthPage mode="register" />} />

        <Route element={<ProtectedRoute />}>
          <Route path="charging" element={<ChargingPage />} />
          <Route path="history" element={<HistoryPage />} />
          <Route path="wallet" element={<WalletPage />} />
        </Route>

        <Route element={<ProtectedRoute admin />}>
          <Route path="admin" element={<AdminLayout />}>
            <Route index element={<AdminDashboard />} />
            <Route path="stations" element={<AdminStations />} />
            <Route path="users" element={<AdminUsers />} />
            <Route path="transactions" element={<AdminTransactions />} />
          </Route>
        </Route>

        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
