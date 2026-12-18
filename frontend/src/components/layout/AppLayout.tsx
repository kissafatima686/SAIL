import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { useLocation } from 'react-router-dom'
import { checkBackendHealth } from '../../services/api'
import type { NotificationItem, SystemHealthStatus } from '../../types/sail'
import { Sidebar } from './Sidebar'
import { Topbar } from './Topbar'

interface AppLayoutProps {
  children: ReactNode
}

const INITIAL_NOTIFICATIONS: NotificationItem[] = [
  {
    id: 'n-stage1',
    title: 'Stage 1 Layout Shell Active',
    description:
      'SOC design system, collapsible sidebar, and responsive topbar are ready. Upcoming stages will populate each page.',
    severity: 'info',
    timestamp: 'Just now',
    read: false,
    route: '/',
  },
  {
    id: 'n-backend',
    title: 'Backend API Bridge Pending (Stage 9)',
    description:
      'Trained PyTorch & Scikit-learn models exist in SAIL/models/; HTTP integration is scheduled for Stage 9.',
    severity: 'warning',
    timestamp: 'System',
    read: false,
    route: '/settings',
  },
]

export function AppLayout({ children }: AppLayoutProps) {
  const location = useLocation()
  const prefersReducedMotion = useReducedMotion()
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [notifications, setNotifications] =
    useState<NotificationItem[]>(INITIAL_NOTIFICATIONS)
  const [health, setHealth] = useState<SystemHealthStatus>({
    backendConnected: false,
    mode: 'preview',
    checkedAt: new Date().toISOString(),
    modelVersion: 'sail-comm-v1.0',
    agentAReady: false,
    agentBReady: false,
    datasetAvailable: false,
    detail: 'Checking local SAIL Python backend...',
  })

  const refreshHealth = useCallback(async () => {
    const status = await checkBackendHealth()
    setHealth(status)
  }, [])

  useEffect(() => {
    void refreshHealth()
  }, [refreshHealth])

  const handleMarkAllRead = () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })))
  }

  return (
    <div className="flex h-screen w-full overflow-hidden bg-sail-bg text-slate-100">
      <Sidebar
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((v) => !v)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
        health={health}
      />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Topbar
          onOpenMobileMenu={() => setMobileOpen(true)}
          health={health}
          onRefreshHealth={() => void refreshHealth()}
          notifications={notifications}
          onMarkAllRead={handleMarkAllRead}
        />

        <main className="flex-1 overflow-y-auto sail-grid-bg p-4 sm:p-6">
          <div className="mx-auto max-w-7xl">
            <AnimatePresence mode="wait">
              <motion.div
                key={location.pathname}
                initial={prefersReducedMotion ? false : { opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={prefersReducedMotion ? undefined : { opacity: 0, y: -6 }}
                transition={{ duration: 0.18, ease: 'easeOut' }}
              >
                {children}
              </motion.div>
            </AnimatePresence>
          </div>
        </main>
      </div>
    </div>
  )
}
