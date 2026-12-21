import { MotionConfig } from 'framer-motion'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from './components/layout/AppLayout'
import { ActivityLogs } from './pages/ActivityLogs'
import { AgentCommunication } from './pages/AgentCommunication'
import { Dashboard } from './pages/Dashboard'
import { Experiments } from './pages/Experiments'
import { Profile } from './pages/Profile'
import { Quarantine } from './pages/Quarantine'
import { Reports } from './pages/Reports'
import { Settings } from './pages/Settings'
import { ThreatMonitoring } from './pages/ThreatMonitoring'

export function App() {
  return (
    <MotionConfig reducedMotion="user">
      <BrowserRouter>
        <AppLayout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/communication" element={<AgentCommunication />} />
            <Route path="/threats" element={<ThreatMonitoring />} />
            <Route path="/quarantine" element={<Quarantine />} />
            <Route path="/logs" element={<ActivityLogs />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/experiments" element={<Experiments />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AppLayout>
      </BrowserRouter>
    </MotionConfig>
  )
}

export default App
