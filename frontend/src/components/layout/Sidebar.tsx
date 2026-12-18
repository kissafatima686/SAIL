import { ChevronLeft, ChevronRight, Shield, X } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import type { SystemHealthStatus } from '../../types/sail'
import { NAV_ITEMS } from './navigation'

interface SidebarProps {
  collapsed: boolean
  onToggleCollapse: () => void
  mobileOpen: boolean
  onCloseMobile: () => void
  health: SystemHealthStatus
}

export function Sidebar({
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
  health,
}: SidebarProps) {
  const sidebarContent = (isMobile: boolean) => {
    const isCollapsed = !isMobile && collapsed

    return (
      <div className="flex h-full flex-col bg-sail-surface border-r border-sail-border/80 select-none">
        {/* Brand Header */}
        <div className="flex h-16 items-center justify-between px-4 border-b border-sail-border/70">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-500/20 to-violet-500/25 border border-cyan-500/40 shadow-glow-cyan">
              <Shield className="h-5 w-5 text-cyan-400" />
              <span className="absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full bg-violet-400 ring-2 ring-sail-surface" />
            </div>
            {!isCollapsed && (
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold tracking-wider text-slate-100">
                    SAIL
                  </span>
                  <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 font-mono text-[10px] font-medium text-cyan-300 border border-cyan-500/30">
                    SOC
                  </span>
                </div>
                <p className="truncate text-[11px] text-slate-400">
                  Secure Agent Interaction
                </p>
              </div>
            )}
          </div>

          {isMobile && (
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close navigation menu"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-sail-panel hover:text-slate-100"
            >
              <X className="h-5 w-5" />
            </button>
          )}
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 space-y-1 overflow-y-auto px-2.5 py-4" aria-label="Primary Navigation">
          {!isCollapsed && (
            <div className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
              Operations
            </div>
          )}

          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.id}
                to={item.path}
                end={item.path === '/'}
                onClick={isMobile ? onCloseMobile : undefined}
                title={isCollapsed ? `${item.label} — ${item.subtitle}` : undefined}
                className={({ isActive }) =>
                  [
                    'group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150',
                    isCollapsed ? 'justify-center px-2' : '',
                    isActive
                      ? 'bg-cyan-500/12 text-cyan-300 border border-cyan-500/30 shadow-glow-cyan'
                      : 'text-slate-400 border border-transparent hover:bg-sail-panel/80 hover:text-slate-100',
                  ].join(' ')
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive && (
                      <span className="absolute left-0 top-1/2 h-5 w-1 -translate-y-1/2 rounded-r-full bg-cyan-400" />
                    )}
                    <Icon
                      className={`h-[18px] w-[18px] shrink-0 transition-colors ${
                        isActive
                          ? 'text-cyan-400'
                          : 'text-slate-400 group-hover:text-slate-200'
                      }`}
                    />
                    {!isCollapsed && (
                      <span className="flex-1 truncate">{item.label}</span>
                    )}
                    {!isCollapsed && item.badge && (
                      <span className="rounded-md bg-violet-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-violet-300 border border-violet-500/30">
                        {item.badge}
                      </span>
                    )}
                  </>
                )}
              </NavLink>
            )
          })}
        </nav>

        {/* Bottom Status, User Profile & Collapse Control */}
        <div className="border-t border-sail-border/70 p-3 space-y-2.5">
          {/* Accurate System Status Indicator */}
          <div
            className={`flex items-center gap-2.5 rounded-lg bg-sail-panel/80 border border-sail-border/70 px-2.5 py-2 ${
              isCollapsed ? 'justify-center' : ''
            }`}
            title={health.detail}
          >
            <span
              className={`h-2.5 w-2.5 shrink-0 rounded-full ${
                health.backendConnected
                  ? 'bg-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.8)]'
                  : 'bg-amber-400'
              }`}
            />
            {!isCollapsed && (
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium text-slate-200">
                  {health.backendConnected ? 'API Connected' : 'UI Preview Mode'}
                </p>
                <p className="truncate font-mono text-[10px] text-slate-400">
                  {health.modelVersion}
                </p>
              </div>
            )}
          </div>

          {/* Current User Profile Chip */}
          <div
            className={`flex items-center gap-2.5 rounded-lg px-2 py-1.5 ${
              isCollapsed ? 'justify-center' : ''
            }`}
            title={isCollapsed ? 'Human Supervisor (SOC Analyst)' : undefined}
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-cyan-500/30 to-violet-500/30 border border-slate-600 text-xs font-semibold text-cyan-200">
              HS
            </div>
            {!isCollapsed && (
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-semibold text-slate-200">
                  Human Supervisor
                </p>
                <p className="truncate text-[11px] text-slate-400">
                  SOC Lead · SAIL v1.0.0
                </p>
              </div>
            )}
          </div>

          {/* Collapse / Expand Toggle (Desktop Only) */}
          {!isMobile && (
            <button
              type="button"
              onClick={onToggleCollapse}
              className="flex w-full items-center justify-center gap-2 rounded-lg border border-sail-border/70 bg-sail-panel/60 px-2.5 py-1.5 text-xs font-medium text-slate-400 transition-colors hover:border-slate-600 hover:text-slate-100"
              aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {isCollapsed ? (
                <ChevronRight className="h-4 w-4" />
              ) : (
                <>
                  <ChevronLeft className="h-4 w-4" />
                  <span>Collapse Sidebar</span>
                </>
              )}
            </button>
          )}
        </div>
      </div>
    )
  }

  return (
    <>
      {/* Desktop Persistent Sidebar */}
      <aside
        className={`hidden lg:block shrink-0 transition-[width] duration-200 ease-out ${
          collapsed ? 'w-[76px]' : 'w-64'
        }`}
      >
        {sidebarContent(false)}
      </aside>

      {/* Mobile Slide-Over Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 max-w-[82vw] h-full">
            {sidebarContent(true)}
          </aside>
        </div>
      )}
    </>
  )
}
