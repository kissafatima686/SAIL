import {
  Eye,
  Filter,
  Radio,
  RefreshCw,
  Search,
  ShieldAlert,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ThreatDetailsDrawer } from '../components/monitoring/ThreatDetailsDrawer'
import {
  fetchApprovals,
  fetchThreats,
  type ApprovalRequestItem,
  type LoggedCommunicationItem,
} from '../services/api'

const RISK_BADGE: Record<string, string> = {
  low: 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300',
  medium: 'border-amber-500/35 bg-amber-500/10 text-amber-300',
  high: 'border-orange-500/35 bg-orange-500/10 text-orange-300',
  critical: 'border-red-500/35 bg-red-500/10 text-red-300',
}

export function ThreatMonitoring() {
  const [items, setItems] = useState<LoggedCommunicationItem[]>([])
  const [approvals, setApprovals] = useState<ApprovalRequestItem[]>([])
  const [loading, setLoading] = useState(true)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const [search, setSearch] = useState('')
  const [threatFilter, setThreatFilter] = useState('all')
  const [riskFilter, setRiskFilter] = useState('all')
  const [deviceFilter, setDeviceFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')
  const [selected, setSelected] = useState<LoggedCommunicationItem | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setErrorMsg(null)
    try {
      const [threatsRes, approvalsRes] = await Promise.all([
        fetchThreats(),
        fetchApprovals(),
      ])
      setItems(threatsRes.communications)
      setApprovals(approvalsRes.requests)
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : 'Backend API offline — start `python -m api.server`',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadData()
  }, [loadData])

  const approvalByMsgId = useMemo(() => {
    const map = new Map<string, ApprovalRequestItem>()
    for (const req of approvals) {
      map.set(req.message_id, req)
    }
    return map
  }, [approvals])

  const counts = useMemo(() => {
    let critical = 0
    let high = 0
    let medium = 0
    let normal = 0
    for (const c of items) {
      const t = c.decoded_prediction?.predicted_threat
      const r = c.decoded_prediction?.predicted_risk
      if (t === 'normal') normal += 1
      if (r === 'critical') critical += 1
      else if (r === 'high') high += 1
      else if (r === 'medium') medium += 1
    }
    return {
      totalThreats: items.length - normal,
      critical,
      high,
      medium,
      normal,
    }
  }, [items])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    return items.filter((item) => {
      const threat = item.decoded_prediction?.predicted_threat ?? ''
      const risk = item.decoded_prediction?.predicted_risk ?? ''
      const liveStatus =
        approvalByMsgId.get(item.message_id)?.approval_status ??
        item.approval_status

      if (threatFilter !== 'all' && threat !== threatFilter) return false
      if (riskFilter !== 'all' && risk !== riskFilter) return false
      if (deviceFilter !== 'all' && item.affected_device !== deviceFilter)
        return false
      if (statusFilter !== 'all' && liveStatus !== statusFilter) return false
      const orig = item.original_event_summary ?? {}
      const userHeadline = String(orig.threat_headline ?? orig.incident_text ?? '')
      if (
        q &&
        !item.event_id.toLowerCase().includes(q) &&
        !item.affected_device.toLowerCase().includes(q) &&
        !threat.toLowerCase().includes(q) &&
        !userHeadline.toLowerCase().includes(q)
      ) {
        return false
      }
      return true
    })
  }, [
    items,
    search,
    threatFilter,
    riskFilter,
    deviceFilter,
    statusFilter,
    approvalByMsgId,
  ])

  return (
    <div className="space-y-6">
      {/* A. Threat Overview Cards */}
      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {[
          { label: 'Total Detected Threats', value: counts.totalThreats, color: 'text-cyan-300' },
          { label: 'Critical Threats', value: counts.critical, color: 'text-red-400' },
          { label: 'High-Risk Threats', value: counts.high, color: 'text-orange-400' },
          { label: 'Medium-Risk Threats', value: counts.medium, color: 'text-amber-300' },
          { label: 'Normal Events', value: counts.normal, color: 'text-emerald-400' },
        ].map((card) => (
          <div key={card.label} className="sail-card p-4">
            <p className="text-[11px] font-medium text-slate-400">{card.label}</p>
            <p className={`mt-1.5 font-mono text-2xl font-bold ${card.color}`}>
              {card.value}
            </p>
          </div>
        ))}
      </section>

      {/* D. Filter Bar */}
      <section className="sail-panel p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search Event ID, device, threat..."
              className="w-full rounded-lg border border-sail-border bg-sail-bg py-1.5 pl-9 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-cyan-500/60 focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <Filter className="h-3.5 w-3.5 text-slate-400" />
            <select
              value={threatFilter}
              onChange={(e) => setThreatFilter(e.target.value)}
              className="rounded-lg border border-sail-border bg-sail-bg px-2.5 py-1.5 text-slate-200"
            >
              <option value="all">All Categories</option>
              <option value="login_anomaly">Login Anomaly</option>
              <option value="unusual_traffic">Unusual Traffic</option>
              <option value="unusual_data_transfer">Unusual Data Transfer</option>
              <option value="suspicious_access">Suspicious Access</option>
              <option value="suspicious_connection">Suspicious Connection</option>
              <option value="normal">Normal</option>
            </select>

            <select
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="rounded-lg border border-sail-border bg-sail-bg px-2.5 py-1.5 text-slate-200"
            >
              <option value="all">All Risk Levels</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>

            <select
              value={deviceFilter}
              onChange={(e) => setDeviceFilter(e.target.value)}
              className="rounded-lg border border-sail-border bg-sail-bg px-2.5 py-1.5 text-slate-200"
            >
              <option value="all">All Devices</option>
              <option value="PC-01">PC-01</option>
              <option value="PC-02">PC-02</option>
              <option value="PC-03">PC-03</option>
              <option value="PC-04">PC-04</option>
              <option value="SRV-01">SRV-01</option>
            </select>

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg border border-sail-border bg-sail-bg px-2.5 py-1.5 text-slate-200"
            >
              <option value="all">All Statuses</option>
              <option value="pending">Pending</option>
              <option value="approved">Approved</option>
              <option value="rejected">Rejected</option>
              <option value="review_requested">Review Requested</option>
              <option value="not_required">Not Required</option>
            </select>

            <button
              type="button"
              onClick={() => void loadData()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-slate-200 hover:border-cyan-500/40"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        </div>
      </section>

      {errorMsg && (
        <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-xs text-amber-200">
          {errorMsg}
        </div>
      )}

      {/* B. Threat Table */}
      <section className="sail-panel overflow-hidden">
        <div className="flex items-center justify-between border-b border-sail-border/70 px-5 py-3.5">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <ShieldAlert className="h-4 w-4 text-cyan-400" />
            Monitored Threat Events ({filtered.length})
          </div>
          <Link
            to="/communication"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-cyan-400 hover:text-cyan-300"
          >
            <Radio className="h-3.5 w-3.5" />
            Analyze New Incident
          </Link>
        </div>

        {filtered.length === 0 ? (
          <div className="px-6 py-12 text-center text-xs text-slate-400">
            No threat records match the current filters. Run an analysis in the{' '}
            <Link to="/communication" className="text-cyan-400 hover:underline">
              Agent Communication Lab
            </Link>{' '}
            to populate live detections.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-sail-border/70 bg-sail-bg/60 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-3">Event ID</th>
                  <th className="px-4 py-3">Device ID</th>
                  <th className="px-4 py-3">Threat Type</th>
                  <th className="px-4 py-3">Risk Level</th>
                  <th className="px-4 py-3">Detection Source</th>
                  <th className="px-4 py-3">Approval Status</th>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sail-border/50">
                {filtered.map((item) => {
                  const risk = item.decoded_prediction?.predicted_risk ?? 'low'
                  const threat = item.decoded_prediction?.predicted_threat ?? 'unknown'
                  const liveStatus =
                    approvalByMsgId.get(item.message_id)?.approval_status ??
                    item.approval_status
                  return (
                    <tr
                      key={item.message_id}
                      onClick={() => setSelected(item)}
                      className="cursor-pointer transition-colors hover:bg-sail-panel/70"
                    >
                      <td className="px-4 py-3 font-mono font-semibold text-cyan-300">
                        {item.event_id}
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-200">
                        {item.affected_device}
                      </td>
                      <td className="px-4 py-3 text-slate-100 max-w-[260px]">
                        {(() => {
                          const orig = item.original_event_summary ?? {}
                          const headline = String(
                            orig.threat_headline ?? orig.incident_text ?? '',
                          ).trim()
                          if (headline) {
                            return (
                              <div>
                                <p className="font-medium text-slate-100 truncate" title={headline}>
                                  {headline}
                                </p>
                                <p className="font-mono text-[10px] text-slate-400 capitalize">
                                  {threat.replace(/_/g, ' ')}
                                </p>
                              </div>
                            )
                          }
                          return (
                            <span className="capitalize">
                              {threat.replace(/_/g, ' ')}
                            </span>
                          )
                        })()}
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-block rounded-md border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase ${
                            RISK_BADGE[risk] ?? RISK_BADGE.low
                          }`}
                        >
                          {risk}
                        </span>
                      </td>
                      <td className="px-4 py-3 font-mono text-violet-300">
                        SAIL [{item.encoded_message.join(',')}]
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-300">
                        {liveStatus}
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-400">
                        {new Date(item.timestamp).toLocaleTimeString()}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation()
                            setSelected(item)
                          }}
                          className="inline-flex items-center gap-1 font-medium text-cyan-400 hover:text-cyan-300"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          View
                        </button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* C. Slide-Over Threat Details Drawer */}
      <ThreatDetailsDrawer
        item={selected}
        approvalReq={selected ? approvalByMsgId.get(selected.message_id) ?? null : null}
        onClose={() => setSelected(null)}
        onDecisionCompleted={() => void loadData()}
      />
    </div>
  )
}
