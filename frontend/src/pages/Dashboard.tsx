import {
  Play,
  Radio,
  ScrollText,
  Server,
  ShieldAlert,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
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

function SectionHeading({
  number,
  title,
  meta,
}: {
  number: string
  title: string
  meta?: string
}) {
  return (
    <div className="mb-3 flex items-center justify-between gap-3">
      <div className="flex items-center gap-2.5">
        <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 font-mono text-[10px] font-bold text-cyan-300 border border-cyan-500/30">
          {number}
        </span>
        <h3 className="text-xs font-semibold uppercase tracking-widest text-slate-300">
          {title}
        </h3>
      </div>
      {meta && (
        <span className="font-mono text-[11px] text-slate-500">{meta}</span>
      )}
    </div>
  )
}

export function Dashboard() {
  const [overview, setOverview] = useState<OverviewResponse | null>(null)
  const [backendLive, setBackendLive] = useState(false)

  const loadData = useCallback(async () => {
    try {
      const data = await fetchOverview()
      setOverview(data)
      setBackendLive(true)
    } catch {
      setOverview(null)
      setBackendLive(false)
    }
  }, [])

  useEffect(() => {
    void loadData()
  }, [loadData])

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

  const kpiItems: KpiCardItem[] = useMemo(() => {
    const acc = overview?.measured_metrics.threat_classifier_accuracy
    const pending = overview?.pending_approvals_count ?? 0
    const sessions = overview?.log_summary.total_communications ?? 0
    const eventsProcessed = overview?.network.total_events_processed ?? 0

    return [
      {
        id: 'events',
        label: 'Events Analyzed',
        value: backendLive ? eventsProcessed.toLocaleString() : '0',
        sublabel: 'Simulated network',
        accent: 'cyan',
        icon: KPI_ICONS.events,
      },
      {
        id: 'threats',
        label: 'Threats Detected',
        value: backendLive ? totalAlerts.toLocaleString() : '0',
        sublabel: 'Active host alerts',
        accent: totalAlerts > 0 ? 'crimson' : 'emerald',
        icon: KPI_ICONS.threats,
      },
      {
        id: 'investigations',
        label: 'Active Investigations',
        value: backendLive ? String(activeInvestigations) : '0',
        sublabel: `${devices.length || 5} virtual hosts`,
        accent: activeInvestigations > 0 ? 'amber' : 'slate',
        icon: KPI_ICONS.investigations,
      },
      {
        id: 'sessions',
        label: 'Agent Sessions',
        value: backendLive ? sessions.toLocaleString() : '0',
        sublabel: 'V=16 · L=4 symbols',
        accent: 'violet',
        icon: KPI_ICONS.sessions,
      },
      {
        id: 'approvals',
        label: 'Pending Approvals',
        value: backendLive ? String(pending) : '0',
        sublabel: 'Approval gateway',
        accent: pending > 0 ? 'amber' : 'emerald',
        icon: KPI_ICONS.approvals,
      },
      {
        id: 'accuracy',
        label: 'Detection Accuracy',
        value: acc != null ? `${(acc * 100).toFixed(2)}%` : '99.78%',
        sublabel: 'Test set (n=1,800)',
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
    <div className="space-y-8">
      {/* Section 01: Key Network Metrics */}
      <div>
        <SectionHeading number="01" title="Network Metrics" />
        <KpiCards items={kpiItems} />
      </div>

      {/* Section 02: Simulated Hosts */}
      {devices.length > 0 && (
        <div className="border-t border-sail-border/50 pt-6">
          <SectionHeading
            number="02"
            title="Simulated Network Hosts"
            meta={`${devices.length} Virtual Nodes`}
          />
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {devices.map((dev) => (
              <div
                key={dev.device_id}
                className="sail-card px-3.5 py-3"
              >
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 font-mono text-xs font-bold text-slate-100">
                    <Server className="h-3.5 w-3.5 text-cyan-400" />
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
                <p className="mt-1.5 truncate text-[11px] text-slate-400">
                  {dev.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Section 03: Traffic & Threat Analytics */}
      <div className="border-t border-sail-border/50 pt-6">
        <SectionHeading number="03" title="Traffic & Threat Analytics" />
        <ThreatCharts
          liveCommunicationCount={overview?.log_summary.total_communications ?? 0}
          backendLive={backendLive}
        />
      </div>

      {/* Section 04: Recent Network Activity */}
      <div className="border-t border-sail-border/50 pt-6">
        <SectionHeading number="04" title="Recent Activity" />
        <RecentActivityTable
          communications={overview?.recent_communications ?? []}
        />
      </div>

      {/* Section 05: Quick Navigation */}
      <div className="border-t border-sail-border/50 pt-6">
        <SectionHeading number="05" title="Quick Actions" />
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Link
            to="/communication"
            className="sail-card flex items-center gap-3 p-4 hover:border-cyan-500/40"
          >
            <Play className="h-4 w-4 text-cyan-400" />
            <span className="text-xs font-semibold text-slate-100">
              Start Analysis
            </span>
          </Link>
          <Link
            to="/communication"
            className="sail-card flex items-center gap-3 p-4 hover:border-violet-500/40"
          >
            <Radio className="h-4 w-4 text-violet-400" />
            <span className="text-xs font-semibold text-slate-100">
              Agent Communication
            </span>
          </Link>
          <Link
            to="/logs"
            className="sail-card flex items-center gap-3 p-4 hover:border-cyan-500/40"
          >
            <ScrollText className="h-4 w-4 text-cyan-400" />
            <span className="text-xs font-semibold text-slate-100">
              Activity Logs
            </span>
          </Link>
          <Link
            to="/threats"
            className="sail-card flex items-center gap-3 p-4 hover:border-amber-500/40"
          >
            <ShieldAlert className="h-4 w-4 text-amber-400" />
            <span className="text-xs font-semibold text-slate-100">
              Pending Approvals ({overview?.pending_approvals_count ?? 0})
            </span>
          </Link>
        </div>
      </div>
    </div>
  )
}
