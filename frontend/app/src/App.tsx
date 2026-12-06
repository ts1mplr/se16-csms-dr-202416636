import type { ReactElement } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import { AuthProvider, useAuth } from './context/AuthContext'
import AdminPage from './pages/AdminPage'
import LoginPage from './pages/LoginPage'
import MapPage from './pages/MapPage'
import ProfilePage from './pages/ProfilePage'
import RegisterPage from './pages/RegisterPage'

function FullScreenMessage({ text }: { text: string }) {
  return <div className="flex h-[60vh] items-center justify-center text-slate-500">{text}</div>
}

function RequireAuth({ children }: { children: ReactElement }) {
  const { user, loading } = useAuth()
  if (loading) return <FullScreenMessage text="Đang tải..." />
  if (!user) return <Navigate to="/login" replace />
  return children
}

function RequireAdmin({ children }: { children: ReactElement }) {
  const { user, loading } = useAuth()
  if (loading) return <FullScreenMessage text="Đang tải..." />
  if (!user) {
    return <Navigate to="/login" replace />
  }
  if (!user.is_admin) {
    return (
      <div className="mx-auto mt-16 max-w-lg rounded-xl bg-white p-8 text-center shadow">
        <h1 className="text-xl font-semibold text-slate-800">Không có quyền truy cập</h1>
        <p className="mt-2 text-sm text-slate-500">
          Tài khoản <span className="font-medium">{user.username}</span> không phải quản trị viên.
        </p>
      </div>
    )
  }
  return children
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <div className="flex min-h-screen flex-col bg-slate-100">
          <Navbar />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<MapPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route
                path="/profile"
                element={
                  <RequireAuth>
                    <ProfilePage />
                  </RequireAuth>
                }
              />
              <Route
                path="/admin"
                element={
                  <RequireAdmin>
                    <AdminPage />
                  </RequireAdmin>
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
        </div>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
