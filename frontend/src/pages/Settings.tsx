import {
  Bell,
  Cpu,
  Lock,
  RefreshCw,
  RotateCcw,
  Server,
  Sliders,
} from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { API_BASE_URL, checkBackendHealth } from '../services/api'
import type { SystemHealthStatus } from '../types/sail'

export function Settings() {
  const [health, setHealth] = useState<SystemHealthStatus | null>(null)
  const [rawHealth, setRawHealth] = useState<Record<string, unknown> | null>(null)
  const [loading, setLoading] = useState(true)
  const [resetMsg, setResetMsg] = useState<string | null>(null)

  const [confidenceThreshold, setConfidenceThreshold] = useState(60)
  const [notifPrefs, setNotifPrefs] = useState({
    criticalThreats: true,
    highRisk: true,
    decodingFailures: true,
    pendingApprovals: true,
    systemErrors: true,
  })
  const [compactLayout, setCompactLayout] = useState(false)

  const loadHealth = useCallback(async () => {
    setLoading(true)
    const status = await checkBackendHealth()
    setHealth(status)
    try {
      const res = await fetch(`${API_BASE_URL}/health`)
      if (res.ok) setRawHealth(await res.json())
      else setRawHealth(null)
    } catch {
      setRawHealth(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadHealth()
  }, [loadHealth])

  const handleResetSimulator = async () => {
    setResetMsg(null)
    try {
      const res = await fetch(`${API_BASE_URL}/network/reset`, { method: 'POST' })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      setResetMsg('All 5 simulated hosts (PC-01..PC-04, SRV-01) reset to NORMAL.')
      void loadHealth()
    } catch {
      setResetMsg('Could not reset simulator — make sure `python -m api.server` is running.')
    }
  }

  return (
    <div className="space-y-6">
      <section className="sail-panel flex flex-wrap items-center justify-between gap-4 p-5">
        <div>
          <h2 className="text-xl font-bold text-slate-100">System Settings</h2>
          <p className="text-xs text-slate-400">
            Configure UI preferences, review read-only model architecture metadata,
            and inspect live backend diagnostics.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadHealth()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-cyan-500/40"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Re-Check Health
        </button>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Read-Only Agent Architecture Settings */}
        <section className="sail-panel p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <Cpu className="h-4 w-4 text-cyan-400" />
              Agent &amp; Protocol Configuration
            </h3>
            <span className="inline-flex items-center gap-1 rounded bg-sail-bg px-2 py-0.5 font-mono text-[10px] text-amber-300 border border-amber-500/30">
              <Lock className="h-3 w-3" />
              WEIGHTS LOCKED
            </span>
          </div>

          <p className="text-[11px] text-slate-400">
            UI controls never silently alter trained neural architecture or model
            weights. Retrain via{' '}
            <code className="font-mono text-cyan-300">python -m training.train_agents</code>.
          </p>

          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Vocabulary Size (Read-Only)</p>
              <p className="mt-1 font-mono font-bold text-slate-100">
                {String(rawHealth?.vocab_size ?? 16)} symbols
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Message Length (Read-Only)</p>
              <p className="mt-1 font-mono font-bold text-slate-100">
                {String(rawHealth?.message_length ?? 4)} tokens (2.0 B)
              </p>
            </div>
          </div>

          <div className="pt-1 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-slate-300">UI Confidence Display Threshold</span>
              <span className="font-mono font-semibold text-cyan-300">
                {confidenceThreshold}%
              </span>
            </div>
            <input
              type="range"
              min={50}
              max={90}
              value={confidenceThreshold}
              onChange={(e) => setConfidenceThreshold(Number(e.target.value))}
              className="mt-2 w-full accent-cyan-400"
            />
          </div>
        </section>

        {/* Notifications & Appearance */}
        <section className="sail-panel p-5 space-y-4">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <Bell className="h-4 w-4 text-violet-400" />
            Notifications &amp; Appearance
          </h3>

          <div className="space-y-2.5 text-xs">
            {(
              [
                ['criticalThreats', 'Critical threat alerts'],
                ['highRisk', 'High-risk threat alerts'],
                ['decodingFailures', 'Agent communication decoding failures'],
                ['pendingApprovals', 'Pending human approval alerts'],
                ['systemErrors', 'Backend / system errors'],
              ] as const
            ).map(([key, label]) => (
              <label
                key={key}
                className="flex items-center justify-between rounded-lg border border-sail-border/60 bg-sail-bg/60 px-3 py-2"
              >
                <span className="text-slate-200">{label}</span>
                <input
                  type="checkbox"
                  checked={notifPrefs[key]}
                  onChange={(e) =>
                    setNotifPrefs({ ...notifPrefs, [key]: e.target.checked })
                  }
                  className="h-4 w-4 accent-cyan-400"
                />
              </label>
            ))}

            <label className="flex items-center justify-between rounded-lg border border-sail-border/60 bg-sail-bg/60 px-3 py-2">
              <span className="flex items-center gap-1.5 text-slate-200">
                <Sliders className="h-3.5 w-3.5 text-cyan-400" />
                Compact SOC table density
              </span>
              <input
                type="checkbox"
                checked={compactLayout}
                onChange={(e) => setCompactLayout(e.target.checked)}
                className="h-4 w-4 accent-violet-400"
              />
            </label>
          </div>
        </section>
      </div>

      {/* Live System Health & Diagnostics */}
      <section className="sail-panel p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <Server className="h-4 w-4 text-emerald-400" />
            Live System Information &amp; Health Diagnostics
          </h3>
          <button
            type="button"
            onClick={() => void handleResetSimulator()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-medium text-amber-300 hover:bg-amber-500/20"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset Simulated Network Hosts
          </button>
        </div>

        {resetMsg && (
          <p className="text-xs text-cyan-300">{resetMsg}</p>
        )}

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
          {[
            ['Backend API', health?.backendConnected ? 'CONNECTED' : 'OFFLINE', Boolean(health?.backendConnected)],
            ['Python Version', String(rawHealth?.python_version ?? '—'), Boolean(rawHealth?.python_version)],
            ['Model Version', String(rawHealth?.model_version ?? 'sail-comm-v1.0'), true],
            ['Dataset Splits (12k)', rawHealth?.dataset_available ? 'AVAILABLE' : 'UNVERIFIED', Boolean(rawHealth?.dataset_available)],
            ['Isolation Forest', rawHealth?.anomaly_detector_ready ? 'READY' : 'OFFLINE', Boolean(rawHealth?.anomaly_detector_ready)],
            ['Random Forest', rawHealth?.threat_classifier_ready ? 'READY' : 'OFFLINE', Boolean(rawHealth?.threat_classifier_ready)],
            ['Agent A (sender.pt)', rawHealth?.agent_a_ready ? 'READY' : 'OFFLINE', Boolean(rawHealth?.agent_a_ready)],
            ['Agent B (receiver.pt)', rawHealth?.agent_b_ready ? 'READY' : 'OFFLINE', Boolean(rawHealth?.agent_b_ready)],
          ].map(([label, value, ok]) => (
            <div
              key={String(label)}
              className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3"
            >
              <p className="text-[10px] text-slate-400">{String(label)}</p>
              <p
                className={`mt-1 font-mono font-semibold ${
                  ok ? 'text-emerald-300' : 'text-amber-300'
                }`}
              >
                {String(value)}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
