import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { formatVnd } from '../lib/format'
import TopUpDialog from './TopUpDialog'

function navClass({ isActive }: { isActive: boolean }): string {
    return `rounded-lg px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-sky-100 text-sky-700' : 'text-slate-600 hover:bg-slate-100'
        }`
}

export default function Navbar() {
    const { user, logout } = useAuth()
    const navigate = useNavigate()
    const [topUpOpen, setTopUpOpen] = useState(false)

    return (
        <>
            <header className="sticky top-0 z-40 flex h-16 items-center gap-3 border-b border-slate-200 bg-white px-4 shadow-sm">
                <Link to="/" className="flex items-center gap-2 text-lg font-bold text-slate-900">
                    <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-600 text-white">
                        ⚡
                    </span>
                    <span className="hidden sm:inline">CSMS</span>
                </Link>

                <nav className="ml-2 flex items-center gap-1">
                    <NavLink to="/" className={navClass} end>
                        Bản đồ
                    </NavLink>
                    {user && (
                        <NavLink to="/profile" className={navClass}>
                            Ví của tôi
                        </NavLink>
                    )}
                    {user?.is_admin && (
                        <NavLink to="/admin" className={navClass}>
                            Quản trị
                        </NavLink>
                    )}
                </nav>

                <div className="ml-auto flex items-center gap-2">
                    {user ? (
                        <>
                            <span className="hidden rounded-lg bg-emerald-50 px-3 py-1.5 text-sm font-semibold text-emerald-700 sm:inline">
                                {formatVnd(user.balance)}
                            </span>
                            <button
                                type="button"
                                onClick={() => setTopUpOpen(true)}
                                className="rounded-lg bg-emerald-600 px-3 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
                            >
                                Nạp tiền
                            </button>
                            <span className="hidden max-w-[10rem] truncate text-sm text-slate-500 md:inline">
                                {user.username}
                                {user.is_admin ? ' (admin)' : ''}
                            </span>
                            <button
                                type="button"
                                onClick={() => {
                                    logout()
                                    navigate('/')
                                }}
                                className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                            >
                                Đăng xuất
                            </button>
                        </>
                    ) : (
                        <>
                            <Link
                                to="/login"
                                className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                            >
                                Đăng nhập
                            </Link>
                            <Link
                                to="/register"
                                className="rounded-lg bg-sky-600 px-3 py-2 text-sm font-semibold text-white hover:bg-sky-700"
                            >
                                Đăng ký
                            </Link>
                        </>
                    )}
                </div>
            </header>

            <TopUpDialog open={topUpOpen} onClose={() => setTopUpOpen(false)} />
        </>
    )
}
