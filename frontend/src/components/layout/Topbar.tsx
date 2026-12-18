import {
  Bell,
  CheckCheck,
  ChevronDown,
  Menu,
  RefreshCw,
  Search,
  Settings,
  User,
} from 'lucide-react'
import { useMemo, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { getProfileInitials, useActiveProfile } from '../../hooks/useActiveProfile'
import type { NotificationItem, SystemHealthStatus } from '../../types/sail'
import { NAV_ITEMS } from './navigation'

interface TopbarProps {
  onOpenMobileMenu: () => void
  health: SystemHealthStatus
  onRefreshHealth: () => void
  notifications: NotificationItem[]
  onMarkAllRead: () => void
}

export function Topbar({
  onOpenMobileMenu,
  health,
  onRefreshHealth,
  notifications,
  onMarkAllRead,
}: TopbarProps) {
  const location = useLocation()
  const navigate = useNavigate()
  const activeProfile = useActiveProfile()
  const initials = getProfileInitials(activeProfile.fullName)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchOpen, setSearchOpen] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)
  const [userMenuOpen, setUserMenuOpen] = useState(false)

  const activeNav = useMemo(() => {
    if (location.pathname.startsWith('/profile')) {
      return {
        label: 'Profile',
        subtitle: 'Supervisor Account & Preferences',
      }
    }
    return (
      NAV_ITEMS.find((n) =>
        n.path === '/'
          ? location.pathname === '/'
          : location.pathname.startsWith(n.path),
      ) ?? NAV_ITEMS[0]
    )
  }, [location.pathname])

  const searchResults = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    if (!q) return []
    const quickEntities = [
      ...NAV_ITEMS.map((item) => ({
        label: item.label,
        meta: item.subtitle,
        path: item.path,
        kind: 'Page',
      })),
      ...['PC-01', 'PC-02', 'PC-03', 'PC-04', 'SRV-01'].map((dev) => ({
        label: dev,
        meta: 'Simulated Network Host',
        path: '/threats',
        kind: 'Device',
      })),
    ]
    return quickEntities
      .filter(
        (e) =>
          e.label.toLowerCase().includes(q) ||
          e.meta.toLowerCase().includes(q) ||
          e.kind.toLowerCase().includes(q),
      )
      .slice(0, 6)
  }, [searchQuery])

  const unreadCount = notifications.filter((n) => !n.read).length

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-sail-border/80 bg-sail-surface/85 px-4 lg:px-6 backdrop-blur-md">
      {/* Left: Mobile Menu + Current Page Title */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="rounded-lg p-2 text-slate-400 hover:bg-sail-panel hover:text-slate-100 lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="min-w-0">
          <h1 className="truncate text-base font-semibold tracking-tight text-slate-100">
            {activeNav.label}
          </h1>
          <p className="hidden sm:block truncate text-xs text-slate-400">
            {activeNav.subtitle}
          </p>
        </div>
      </div>

      {/* Center: Global Search */}
      <div className="relative hidden md:block w-full max-w-sm">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => {
            setSearchQuery(e.target.value)
            setSearchOpen(true)
          }}
          onFocus={() => setSearchOpen(true)}
          onBlur={() => window.setTimeout(() => setSearchOpen(false), 180)}
          placeholder="Search pages, devices (PC-04, SRV-01)..."
          className="w-full rounded-lg border border-sail-border/80 bg-sail-bg/80 py-1.5 pl-9 pr-3 text-sm text-slate-200 placeholder:text-slate-500 focus:border-cyan-500/60 focus:outline-none focus:ring-1 focus:ring-cyan-500/40"
        />
        {searchOpen && searchQuery.trim() && (
          <div className="absolute left-0 right-0 top-full mt-1.5 rounded-xl border border-sail-border bg-sail-surface p-1.5 shadow-panel">
            {searchResults.length === 0 ? (
              <div className="px-3 py-2 text-xs text-slate-400">
                No matching pages or simulated hosts.
              </div>
            ) : (
              searchResults.map((hit, idx) => (
                <button
                  key={`${hit.label}-${idx}`}
                  type="button"
                  onMouseDown={() => {
                    navigate(hit.path)
                    setSearchQuery('')
                    setSearchOpen(false)
                  }}
                  className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs hover:bg-sail-panel"
                >
                  <div>
                    <div className="font-medium text-slate-100">{hit.label}</div>
                    <div className="text-[11px] text-slate-400">{hit.meta}</div>
                  </div>
                  <span className="rounded bg-sail-elevated px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                    {hit.kind}
                  </span>
                </button>
              ))
            )}
          </div>
        )}
      </div>

      {/* Right: Connection Status, Notifications, User Dropdown */}
      <div className="flex items-center gap-2">
        {/* Minimal Status Dot Refresh Button */}
        <button
          type="button"
          onClick={onRefreshHealth}
          title={health.backendConnected ? 'Backend Online (Click to refresh)' : 'Backend Offline (Click to re-check)'}
          className="hidden sm:flex items-center gap-2 rounded-lg border border-sail-border/70 bg-sail-panel/70 px-2.5 py-2 text-xs text-slate-300 transition-colors hover:border-slate-600 hover:text-white"
        >
          <span
            className={`h-2.5 w-2.5 rounded-full ${
              health.backendConnected
                ? 'bg-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.85)]'
                : 'bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.85)]'
            }`}
          />
          <RefreshCw className="h-3.5 w-3.5 opacity-75" />
        </button>

        {/* Notifications Dropdown */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setNotifOpen((v) => !v)
              setUserMenuOpen(false)
            }}
            aria-label="Notifications"
            className="relative rounded-lg border border-sail-border/70 bg-sail-panel/70 p-2 text-slate-300 transition-colors hover:border-slate-600 hover:text-white"
          >
            <Bell className="h-4 w-4" />
            {unreadCount > 0 && (
              <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-cyan-500 px-1 font-mono text-[10px] font-bold text-slate-950">
                {unreadCount}
              </span>
            )}
          </button>

          {notifOpen && (
            <div className="absolute right-0 mt-2 w-80 rounded-xl border border-sail-border bg-sail-surface p-3 shadow-panel">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Notifications
                </span>
                {unreadCount > 0 && (
                  <button
                    type="button"
                    onClick={onMarkAllRead}
                    className="flex items-center gap-1 text-[11px] text-cyan-400 hover:text-cyan-300"
                  >
                    <CheckCheck className="h-3.5 w-3.5" />
                    Mark all read
                  </button>
                )}
              </div>
              <div className="max-h-64 space-y-1.5 overflow-y-auto">
                {notifications.map((n) => (
                  <button
                    key={n.id}
                    type="button"
                    onClick={() => {
                      if (n.route) navigate(n.route)
                      setNotifOpen(false)
                    }}
                    className={`w-full rounded-lg border p-2.5 text-left transition-colors ${
                      n.read
                        ? 'border-transparent bg-sail-panel/40 text-slate-400'
                        : 'border-sail-border/70 bg-sail-panel text-slate-200 hover:border-cyan-500/40'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold">{n.title}</span>
                      <span className="font-mono text-[10px] text-slate-500">
                        {n.timestamp}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-slate-400">
                      {n.description}
                    </p>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* User Avatar Dropdown */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setUserMenuOpen((v) => !v)
              setNotifOpen(false)
            }}
            className="flex items-center gap-2 rounded-lg border border-sail-border/70 bg-sail-panel/70 px-2 py-1.5 text-xs text-slate-200 transition-colors hover:border-slate-600"
          >
            {activeProfile.avatarDataUrl ? (
              <img
                src={activeProfile.avatarDataUrl}
                alt={activeProfile.fullName}
                className="h-6 w-6 rounded-full object-cover border border-cyan-500/40"
              />
            ) : (
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-gradient-to-br from-cyan-500/40 to-violet-500/40 font-semibold text-cyan-100">
                {initials}
              </span>
            )}
            <span className="hidden sm:inline font-medium max-w-[120px] truncate">
              {activeProfile.fullName}
            </span>
            <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
          </button>

          {userMenuOpen && (
            <div className="absolute right-0 mt-2 w-48 rounded-xl border border-sail-border bg-sail-surface p-1.5 shadow-panel">
              <div className="border-b border-sail-border/70 px-3 py-2">
                <p className="truncate text-xs font-semibold text-slate-100">
                  {activeProfile.fullName}
                </p>
                <p className="truncate text-[11px] text-slate-400">
                  {activeProfile.email}
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  navigate('/profile')
                  setUserMenuOpen(false)
                }}
                className="mt-1 flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs text-slate-300 hover:bg-sail-panel hover:text-white"
              >
                <User className="h-3.5 w-3.5 text-cyan-400" />
                Profile
              </button>
              <button
                type="button"
                onClick={() => {
                  navigate('/settings')
                  setUserMenuOpen(false)
                }}
                className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs text-slate-300 hover:bg-sail-panel hover:text-white"
              >
                <Settings className="h-3.5 w-3.5 text-violet-400" />
                Settings
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}
