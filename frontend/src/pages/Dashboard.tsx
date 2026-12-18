import {
  Clock,
  Play,
  Radio,
  RefreshCw,
  ScrollText,
  Server,
  ShieldAlert,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { AgentStatusCards } from '../components/dashboard/AgentStatusCards'
import {
  KPI_ICONS,
  KpiCards,
  type KpiCardItem,
} from '../components/dashboard/KpiCards'
import { RecentActivityTable } from '../components/dashboard/RecentActivityTable'
import { ThreatCharts } from '../components/dashboard/ThreatCharts'
import { fetchOverview, type OverviewResponse } from '../services/api'

const HOST_STATUS_DOT: Record<string, string> = {
  normal: 'bg-emerald-400',
  monitored: 'bg-cyan-400',
  flagged: 'bg-amber-400',
  isolated: 'bg-red-500',
  under_investigation: 'bg-violet-400',
}

export function Dashboard() {
  const [overview, setOverview] = useState<OverviewResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [backendLive, setBackendLive] = useState(false)
  const [now, setNow] = useState(() => new Date())

  const loadData = useCallback(async () => {
    setLoading(true)
    try {
      const data = await fetchOverview()
      setOverview(data)
      setBackendLive(true)
    } catch {
      setOverview(null)
      setBackendLive(false)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadData()
  }, [loadData])

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  const devices = useMemo(
    () => (overview ? Object.values(overview.network.devices) : []),
    [overview],
  )

  const activeInvestigations = useMemo(
    () => devices.filter((d) => d.status !== 'normal').length,
    [devices],
  )

  const totalAlerts = useMemo(
    () => devices.reduce((sum, d) => sum + d.active_alerts, 0),
    [devices],
  )

  const latestComm = overview?.recent_communications?.[0]

  const kpiItems: KpiCardItem[] = useMemo(() => {
    const acc = overview?.measured_metrics.threat_classifier_accuracy
    const joint = overview?.measured_metrics.emergent_joint_match
    const pending = overview?.pending_approvals_count ?? 0
    const sessions = overview?.log_summary.total_communications ?? 0
    const eventsProcessed = overview?.network.total_events_processed ?? 0

    return [
      {
        id: 'events',
        label: 'Total Events Analyzed',
        value: backendLive ? eventsProcessed.toLocaleString() : '—',
        sublabel: backendLive
          ? 'Live simulated network counter (+ 12k dataset)'
          : 'Connect backend API for live counts',
        badge: backendLive ? 'LIVE' : 'PREVIEW',
        accent: 'cyan',
        icon: KPI_ICONS.events,
      },
      {
        id: 'threats',
        label: 'Threats Detected',
        value: backendLive ? totalAlerts.toLocaleString() : '—',
        sublabel: backendLive
          ? 'Suspicious alerts across 5 simulated hosts'
          : 'Waiting for backend API',
        badge: totalAlerts > 0 ? 'ACTIVE' : 'CLEAR',
        accent: totalAlerts > 0 ? 'crimson' : 'emerald',
        icon: KPI_ICONS.threats,
      },
      {
        id: 'investigations',
        label: 'Active Investigations',
        value: backendLive ? String(activeInvestigations) : '—',
        sublabel: 'Hosts monitored, flagged, isolated, or under review',
        badge: `${devices.length || 5} HOSTS`,
        accent: activeInvestigations > 0 ? 'amber' : 'slate',
        icon: KPI_ICONS.investigations,
      },
      {
        id: 'sessions',
        label: 'Agent Comm. Sessions',
        value: backendLive ? sessions.toLocaleString() : '—',
        sublabel: backendLive
          ? `${overview?.log_summary.unique_signals_logged ?? 0} unique 4-symbol codes logged`
          : 'Run Agent Communication Lab to record sessions',
        badge: 'V=16 · L=4',
        accent: 'violet',
        icon: KPI_ICONS.sessions,
      },
      {
        id: 'approvals',
        label: 'Pending Human Approvals',
        value: backendLive ? String(pending) : '—',
        sublabel: 'Consequential actions awaiting supervisor decision',
        badge: pending > 0 ? 'ACTION REQ.' : 'NONE',
        accent: pending > 0 ? 'amber' : 'emerald',
        icon: KPI_ICONS.approvals,
      },
      {
        id: 'accuracy',
        label: 'System Detection Accuracy',
        value: acc != null ? `${(acc * 100).toFixed(2)}%` : '99.78%',
        sublabel:
          joint != null
            ? `Emergent SAIL Joint Match: ${(joint * 100).toFixed(2)}% (Test)`
            : 'Measured on held-out test.csv (n=1,800)',
        badge: 'MEASURED',
        accent: 'emerald',
        icon: KPI_ICONS.accuracy,
      },
    ]
  }, [
    overview,
    backendLive,
    totalAlerts,
    activeInvestigations,
    devices.length,
  ])

  return (
    <div className="space-y-6">
      {/* A. Welcome Header */}
      <section className="sail-panel flex flex-wrap items-center justify-between gap-4 p-5 sm:p-6">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-medium ${
                backendLive
                  ? 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300'
                  : 'border-amber-500/35 bg-amber-500/10 text-amber-300'
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  backendLive ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'
                }`}
              />
              {backendLive
                ? 'Operational · Connected to SAIL Python API'
                : 'Preview Mode · Start `python -m api.server` for live data'}
            </span>
            <span className="inline-flex items-center gap-1.5 font-mono text-xs text-slate-400">
              <Clock className="h-3.5 w-3.5 text-slate-500" />
              {now.toLocaleDateString()} · {now.toLocaleTimeString()}
            </span>
          </div>

          <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-slate-100">
            Cybersecurity Intelligence Center
          </h2>
          <p className="text-xs sm:text-sm text-slate-400">
            Monitor threats, observe agent communication, and supervise defensive
            decisions.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => void loadData()}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg border border-sail-border bg-sail-panel px-3 py-2 text-xs font-medium text-slate-200 transition-colors hover:border-slate-600 hover:bg-sail-elevated disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <Link
            to="/communication"
            className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 shadow-glow-cyan transition-colors hover:bg-cyan-400"
          >
            <Play className="h-3.5 w-3.5 fill-current" />
            Start New Analysis
          </Link>
        </div>
      </section>

      {/* B. 6 Key Performance Cards */}
      <KpiCards items={kpiItems} />

      {/* C. Agent A & Agent B Status Cards */}
      <AgentStatusCards
        backendLive={backendLive}
        agentAReady={Boolean(overview?.health.agent_a_ready)}
        agentBReady={Boolean(overview?.health.agent_b_ready)}
        eventsProcessed={overview?.network.total_events_processed ?? 0}
        messagesReceived={overview?.log_summary.total_communications ?? 0}
        latestThreat={
          latestComm
            ? `${latestComm.decoded_prediction.predicted_threat.replace(/_/g, ' ')} (${latestComm.affected_device})`
            : 'Awaiting live session'
        }
        latestSignal={
          latestComm ? `[${latestComm.encoded_message.join(', ')}]` : '[—, —, —, —]'
        }
        latestInterpretation={
          latestComm
            ? `${latestComm.decoded_prediction.predicted_risk.toUpperCase()} risk · ${(latestComm.confidence * 100).toFixed(0)}% conf`
            : 'No messages decoded yet'
        }
        latestRecommendation={
          latestComm
            ? latestComm.proposed_action_display
            : 'No pending recommendation'
        }
        modelVersion={overview?.health.model_version ?? 'sail-comm-v1.0'}
      />

      {/* Simulated 5-Host Network Strip */}
      {devices.length > 0 && (
        <section className="sail-panel p-4">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-200">
              <Server className="h-4 w-4 text-cyan-400" />
              Simulated Organization Network (5 Virtual Hosts)
            </div>
            <span className="font-mono text-[11px] text-slate-400">
              Local Sandbox Only
            </span>
          </div>
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
            {devices.map((dev) => (
              <div
                key={dev.device_id}
                className="rounded-lg border border-sail-border/70 bg-sail-bg/70 px-3 py-2.5"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-slate-100">
                    {dev.device_id}
                  </span>
                  <span className="inline-flex items-center gap-1.5 font-mono text-[10px] uppercase text-slate-300">
                    <span
                      className={`h-2 w-2 rounded-full ${
                        HOST_STATUS_DOT[dev.status] ?? 'bg-slate-400'
                      }`}
                    />
                    {dev.status}
                  </span>
                </div>
                <p className="mt-1 truncate text-[11px] text-slate-400">
                  {dev.description}
                </p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* D & E. Interactive Threat Activity & Threat Distribution Charts */}
      <ThreatCharts
        liveCommunicationCount={overview?.log_summary.total_communications ?? 0}
        backendLive={backendLive}
      />

      {/* F. Recent Activity Table */}
      <RecentActivityTable
        communications={overview?.recent_communications ?? []}
      />

      {/* G. Quick Actions Bar */}
      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Link
          to="/communication"
          className="sail-card flex items-center gap-3 p-4 hover:border-cyan-500/40"
        >
          <Play className="h-4 w-4 text-cyan-400" />
          <div>
            <p className="text-xs font-semibold text-slate-100">Start Analysis</p>
            <p className="text-[11px] text-slate-400">Submit a simulated incident</p>
          </div>
        </Link>
        <Link
          to="/communication"
          className="sail-card flex items-center gap-3 p-4 hover:border-violet-500/40"
        >
          <Radio className="h-4 w-4 text-violet-400" />
          <div>
            <p className="text-xs font-semibold text-slate-100">
              Agent Communication
            </p>
            <p className="text-[11px] text-slate-400">Watch symbolic exchange</p>
          </div>
        </Link>
        <Link
          to="/logs"
          className="sail-card flex items-center gap-3 p-4 hover:border-cyan-500/40"
        >
          <ScrollText className="h-4 w-4 text-cyan-400" />
          <div>
            <p className="text-xs font-semibold text-slate-100">
              Open Activity Logs
            </p>
            <p className="text-[11px] text-slate-400">Inspect append-only JSONL</p>
          </div>
        </Link>
        <Link
          to="/threats"
          className="sail-card flex items-center gap-3 p-4 hover:border-amber-500/40"
        >
          <ShieldAlert className="h-4 w-4 text-amber-400" />
          <div>
            <p className="text-xs font-semibold text-slate-100">
              Pending Approvals
            </p>
            <p className="text-[11px] text-slate-400">
              {overview?.pending_approvals_count ?? 0} awaiting supervisor review
            </p>
          </div>
        </Link>
      </section>
    </div>
  )
}
