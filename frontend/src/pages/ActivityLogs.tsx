import {
  Download,
  Eye,
  Lock,
  Printer,
  RefreshCw,
  ScrollText,
  Search,
  X,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  fetchEventStory,
  fetchLogs,
  type AuditLogRecord,
  type OverviewResponse,
} from '../services/api'

type LogTab =
  | 'all'
  | 'agent_a'
  | 'agent_b'
  | 'communication'
  | 'detection'
  | 'approval'
  | 'system'

const LOG_TABS: Array<{ id: LogTab; label: string }> = [
  { id: 'all', label: 'All Logs' },
  { id: 'agent_a', label: 'Agent A Logs' },
  { id: 'agent_b', label: 'Agent B Logs' },
  { id: 'communication', label: 'Communication Logs' },
  { id: 'detection', label: 'Threat Detection' },
  { id: 'approval', label: 'Human Approval' },
  { id: 'system', label: 'System Logs' },
]

function escapeHtml(val: unknown): string {
  return String(val ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function downloadAuditPdf(title: string, items: AuditLogRecord[]) {
  const win = window.open('', '_blank', 'width=1024,height=740')
  if (!win) {
    window.print()
    return
  }

  const rowsHtml = items
    .map((r, idx) => {
      const orig = (r.original_event_summary ?? {}) as Record<string, unknown>
      const incident = String(orig.incident_text ?? orig.threat_headline ?? '').trim()
      const digits = r.encoded_message ?? []
      const code = digits.length ? `[${digits.join(' | ')}]` : '—'
      const pred = r.decoded_prediction
      const slotDecode =
        digits.length === 4 && pred
          ? `S1(${digits[0]}): ${(pred.predicted_threat ?? '').replace(/_/g, ' ')}<br/>` +
            `S2(${digits[1]}): ${(pred.predicted_risk ?? '').toUpperCase()}<br/>` +
            `S3(${digits[2]}): ${pred.predicted_device ?? r.affected_device ?? '—'}<br/>` +
            `S4(${digits[3]}): ${r.proposed_action_display ?? r.proposed_action ?? '—'}`
          : r.new_status
            ? `${r.previous_status} → ${r.new_status}`
            : r.notes ?? '—'
      const solution = r.proposed_action_display ?? r.proposed_action ?? '—'
      return `
        <tr>
          <td>${idx + 1}</td>
          <td>${escapeHtml(new Date(r.timestamp).toLocaleString())}</td>
          <td><code>${escapeHtml(r.event_id ?? '—')}</code></td>
          <td><code>${escapeHtml(code)}</code>${incident ? `<div class="sub">${escapeHtml(incident)}</div>` : ''}</td>
          <td><code>${escapeHtml(code)}</code></td>
          <td>${slotDecode}</td>
          <td>${escapeHtml(solution)}</td>
        </tr>`
    })
    .join('')

  win.document.write(`<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>${escapeHtml(title)}</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; color: #0f172a; margin: 28px; }
    .header { border-bottom: 2px solid #0f172a; padding-bottom: 12px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: flex-end; }
    .brand { font-size: 20px; font-weight: 800; letter-spacing: 0.02em; color: #0f172a; margin: 0; }
    .subbrand { font-size: 12px; color: #475569; margin: 3px 0 0; }
    .meta { text-align: right; font-size: 11px; color: #334155; line-height: 1.5; }
    table { width: 100%; border-collapse: collapse; font-size: 11px; }
    th, td { border: 1px solid #cbd5e1; padding: 7px 8px; text-align: left; vertical-align: top; }
    th { background: #0f172a; color: #ffffff; text-transform: uppercase; font-size: 10px; letter-spacing: 0.04em; }
    tr:nth-child(even) td { background: #f8fafc; }
    code { font-family: Consolas, ui-monospace, monospace; font-weight: 600; color: #0f172a; }
    .sub { font-size: 10px; color: #475569; margin-top: 3px; }
    .footer { margin-top: 16px; font-size: 10px; color: #64748b; text-align: right; }
    @media print { body { margin: 10mm; } }
  </style>
</head>
<body>
  <div class="header">
    <div>
      <h1 class="brand">SAIL AUDIT REPORT</h1>
      <p class="subbrand">${escapeHtml(title)} · Secure Agent Interaction Language</p>
    </div>
    <div class="meta">
      <div><strong>Generated:</strong> ${escapeHtml(new Date().toLocaleString())}</div>
      <div><strong>Total Records:</strong> ${items.length}</div>
    </div>
  </div>
  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>Timestamp</th>
        <th>Event ID</th>
        <th>Agent A Code &amp; Input</th>
        <th>Agent B Code</th>
        <th>Decoded Slots (Words)</th>
        <th>Solution</th>
      </tr>
    </thead>
    <tbody>${rowsHtml}</tbody>
  </table>
  <div class="footer">SAIL — Emergent Multi-Agent Communication Audit Log (Save as PDF)</div>
</body>
</html>`)
  win.document.close()
  win.focus()
  win.setTimeout(() => {
    win.print()
  }, 250)
}

export function ActivityLogs() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [records, setRecords] = useState<AuditLogRecord[]>([])
  const [summary, setSummary] = useState<OverviewResponse['log_summary'] | null>(null)
  const [loading, setLoading] = useState(true)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const [activeTab, setActiveTab] = useState<LogTab>('all')
  const [search, setSearch] = useState('')
  const [deviceFilter, setDeviceFilter] = useState('all')
  const [selectedRecord, setSelectedRecord] = useState<AuditLogRecord | null>(null)
  const [eventStory, setEventStory] = useState<AuditLogRecord[]>([])
  const [storyEventId, setStoryEventId] = useState<string | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setErrorMsg(null)
    try {
      const data = await fetchLogs()
      setRecords(data.records)
      setSummary(data.summary)
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : 'Backend API offline — start `python -m api.server` to view live audit logs.',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadData()
  }, [loadData])

  const openInspector = useCallback(async (rec: AuditLogRecord) => {
    setSelectedRecord(rec)
    if (rec.event_id) {
      setStoryEventId(rec.event_id)
      try {
        const res = await fetchEventStory(rec.event_id)
        setEventStory(res.chronological_records)
      } catch {
        setEventStory([rec])
      }
    } else {
      setStoryEventId(null)
      setEventStory([rec])
    }
  }, [])

  // Auto-open event timeline if navigated via /logs?event_id=EVT-...
  useEffect(() => {
    const paramEventId = searchParams.get('event_id')
    if (paramEventId && records.length > 0) {
      const match = records.find((r) => r.event_id === paramEventId)
      if (match) {
        void openInspector(match)
        setSearchParams({}, { replace: true })
      }
    }
  }, [searchParams, records, openInspector, setSearchParams])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    return records.filter((rec) => {
      const rt = rec.record_type
      if (activeTab === 'agent_a' && rt !== 'communication') return false
      if (activeTab === 'agent_b' && rt !== 'communication' && rt !== 'decoding_failure')
        return false
      if (activeTab === 'communication' && rt !== 'communication') return false
      if (
        activeTab === 'detection' &&
        !(
          rt === 'communication' &&
          rec.decoded_prediction?.predicted_threat !== 'normal'
        )
      ) {
        return false
      }
      if (
        activeTab === 'approval' &&
        rt !== 'approval_decision' &&
        rt !== 'invalid_action_request' &&
        rt !== 'simulation_outcome'
      ) {
        return false
      }
      if (
        activeTab === 'system' &&
        rt !== 'training_run' &&
        rt !== 'decoding_failure' &&
        rt !== 'simulation_outcome'
      ) {
        return false
      }

      if (deviceFilter !== 'all' && rec.affected_device !== deviceFilter) return false

      if (q) {
        const hay = JSON.stringify(rec).toLowerCase()
        if (!hay.includes(q)) return false
      }
      return true
    })
  }, [records, activeTab, search, deviceFilter])

  return (
    <div className="space-y-6">
      {/* Compact Action Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/35 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-emerald-300">
            <Lock className="h-3 w-3" />
            APPEND-ONLY
          </span>
          {summary && (
            <span className="font-mono text-xs text-slate-400">
              {summary.total_records} records · {summary.total_communications} exchanges
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => downloadAuditPdf('Activity & Communication Logs', filtered)}
            disabled={filtered.length === 0}
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-40"
          >
            <Printer className="h-3.5 w-3.5 text-cyan-300" />
            Download as PDF
          </button>
          <button
            type="button"
            onClick={() => void loadData()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-slate-500"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* A. 7 Category Tabs + Search/Filter */}
      <section className="sail-panel p-4 space-y-3">
        <div className="flex flex-wrap gap-1.5 border-b border-sail-border/70 pb-3">
          {LOG_TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setActiveTab(t.id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                activeTab === t.id
                  ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40'
                  : 'text-slate-400 border border-transparent hover:bg-sail-panel hover:text-slate-200'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search Event ID, Message ID, signal, action, reviewer..."
              className="w-full rounded-lg border border-sail-border bg-sail-bg py-1.5 pl-9 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-cyan-500/60 focus:outline-none"
            />
          </div>
          <select
            value={deviceFilter}
            onChange={(e) => setDeviceFilter(e.target.value)}
            className="rounded-lg border border-sail-border bg-sail-bg px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="all">All Devices</option>
            <option value="PC-01">PC-01</option>
            <option value="PC-02">PC-02</option>
            <option value="PC-03">PC-03</option>
            <option value="PC-04">PC-04</option>
            <option value="SRV-01">SRV-01</option>
          </select>
        </div>
      </section>

      {errorMsg && (
        <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-xs text-amber-200">
          {errorMsg}
        </div>
      )}

      {/* B. Log Table */}
      <section className="sail-panel overflow-hidden">
        <div className="flex items-center justify-between border-b border-sail-border/70 px-5 py-3">
          <span className="flex items-center gap-2 text-xs font-semibold text-slate-200">
            <ScrollText className="h-4 w-4 text-cyan-400" />
            Audit Records ({filtered.length})
          </span>
          <button
            type="button"
            disabled={records.length === 0}
            onClick={() => downloadAuditPdf('Complete Audit Records', records)}
            className="inline-flex items-center gap-1.5 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-1 text-[11px] font-medium text-cyan-300 transition-colors hover:bg-cyan-500/20 disabled:opacity-40"
          >
            <Download className="h-3.5 w-3.5" />
            Download All as PDF ({records.length})
          </button>
        </div>

        {filtered.length === 0 ? (
          <div className="px-6 py-12 text-center text-xs text-slate-400">
            No audit records match your filter. Analyze an incident in the Agent
            Communication Lab to write real records to{' '}
            <code className="font-mono text-cyan-300">logs/audit_log.jsonl</code>.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-sail-border/70 bg-sail-bg/60 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Time</th>
                  <th className="px-4 py-3">Event</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Agent A Code</th>
                  <th className="px-4 py-3">Agent B Code</th>
                  <th className="px-4 py-3">Decoded Meaning</th>
                  <th className="px-4 py-3 text-right">Inspect</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sail-border/50">
                {filtered.map((rec, idx) => (
                  <tr
                    key={`${rec.message_id ?? rec.action_id ?? idx}-${rec.timestamp}`}
                    onClick={() => void openInspector(rec)}
                    className="cursor-pointer transition-colors hover:bg-sail-panel/70"
                  >
                    <td className="px-4 py-3 font-mono text-slate-300">
                      {rec.message_id ?? rec.action_id ?? `LOG-${idx + 1}`}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400">
                      {new Date(rec.timestamp).toLocaleTimeString()}
                    </td>
                    <td className="px-4 py-3 font-mono font-medium text-cyan-300">
                      {rec.event_id ?? '—'}
                    </td>
                    <td className="px-4 py-3 font-mono text-[11px] uppercase text-violet-300">
                      {rec.record_type.replace(/_/g, ' ')}
                    </td>
                    <td className="px-4 py-3 font-mono font-semibold text-cyan-300">
                      {rec.encoded_message
                        ? `[${rec.encoded_message.join(' | ')}]`
                        : '—'}
                    </td>
                    <td className="px-4 py-3 font-mono font-semibold text-violet-300">
                      {rec.encoded_message
                        ? `[${rec.encoded_message.join(' | ')}]`
                        : rec.affected_device ?? '—'}
                    </td>
                    <td className="max-w-xs truncate px-4 py-3 text-slate-200">
                      {rec.decoded_prediction
                        ? `${(rec.decoded_prediction.predicted_threat ?? '').replace(/_/g, ' ')} · ${(rec.decoded_prediction.predicted_risk ?? '').toUpperCase()} · ${rec.decoded_prediction.predicted_device ?? rec.affected_device ?? '—'}`
                        : rec.new_status
                          ? `${rec.previous_status} → ${rec.new_status}`
                          : rec.notes ?? rec.error ?? '—'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-3">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation()
                            downloadAuditPdf(
                              `Single Record Report — ${rec.event_id ?? rec.message_id ?? 'LOG'}`,
                              [rec],
                            )
                          }}
                          title="Print / Save this record as PDF"
                          className="inline-flex items-center gap-1 font-medium text-slate-300 hover:text-cyan-300"
                        >
                          <Printer className="h-3.5 w-3.5" />
                          PDF
                        </button>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation()
                            void openInspector(rec)
                          }}
                          className="inline-flex items-center gap-1 font-medium text-cyan-400 hover:text-cyan-300"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          View
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* C. Detailed Log Viewer & Chronological Event Timeline Modal */}
      {selectedRecord && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-sm">
          <div
            className="fixed inset-0"
            onClick={() => setSelectedRecord(null)}
            aria-hidden="true"
          />
          <aside className="relative z-10 flex h-full w-full max-w-xl flex-col border-l border-sail-border bg-sail-surface shadow-panel">
            <div className="flex items-center justify-between border-b border-sail-border/80 px-5 py-4">
              <h3 className="font-mono text-sm font-bold text-slate-100">
                Audit Inspector {storyEventId ? `· ${storyEventId}` : ''}
              </h3>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() =>
                    downloadAuditPdf(
                      `Event Audit Report ${storyEventId ? `— ${storyEventId}` : ''}`,
                      eventStory,
                    )
                  }
                  className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-2.5 py-1 text-[11px] font-semibold text-cyan-200 hover:bg-cyan-500/25"
                >
                  <Printer className="h-3.5 w-3.5" />
                  Save PDF
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedRecord(null)}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-sail-panel hover:text-white"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>

            <div className="flex-1 space-y-4 overflow-y-auto p-5 text-xs">
              {eventStory.map((entry, idx) => (
                <div
                  key={`${entry.timestamp}-${idx}`}
                  className="rounded-xl border border-sail-border/80 bg-sail-bg/75 p-4 space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <span className="rounded bg-cyan-500/15 px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-cyan-300 border border-cyan-500/30">
                      {entry.record_type.replace(/_/g, ' ')}
                    </span>
                    <span className="font-mono text-[10px] text-slate-400">
                      {new Date(entry.timestamp).toLocaleString()}
                    </span>
                  </div>

                  {entry.record_type === 'communication' && (() => {
                    const orig = (entry.original_event_summary ?? {}) as Record<string, unknown>
                    const incidentMsg = String(orig.incident_text ?? '').trim()
                    const digits = entry.encoded_message ?? []
                    const pred = entry.decoded_prediction
                    const agentASlots = [
                      {
                        role: 'Source Host',
                        word: String(orig.device_id ?? entry.affected_device ?? '—'),
                        color: 'text-cyan-300 font-mono font-semibold',
                      },
                      {
                        role: 'Traffic / Logins',
                        word: `Logins: ${String(orig.failed_logins ?? '—')} · Req/m: ${String(orig.requests_per_minute ?? '—')}`,
                        color: 'text-slate-100 font-mono',
                      },
                      {
                        role: 'Data / Access',
                        word: `${String(orig.data_transfer_mb ?? '—')} MB · Unusual: ${String(orig.unusual_access ?? 0)}`,
                        color: 'text-slate-100 font-mono',
                      },
                      {
                        role: 'Conn. Context',
                        word: `Conn/m: ${String(orig.connection_frequency ?? '—')} · ${String(orig.event_duration ?? '—')}s`,
                        color: 'text-slate-200 font-mono',
                      },
                    ]
                    const agentBSlots = [
                      {
                        role: 'Threat',
                        word: (pred?.predicted_threat ?? 'unknown').replace(/_/g, ' '),
                        conf:
                          pred?.threat_confidence !== undefined
                            ? `${(pred.threat_confidence * 100).toFixed(0)}%`
                            : '',
                        color: 'text-slate-100 capitalize',
                      },
                      {
                        role: 'Risk',
                        word: (pred?.predicted_risk ?? 'unknown').toUpperCase(),
                        conf:
                          pred?.risk_confidence !== undefined
                            ? `${(pred.risk_confidence * 100).toFixed(0)}%`
                            : '',
                        color: 'text-amber-300 font-bold',
                      },
                      {
                        role: 'Device',
                        word: pred?.predicted_device ?? entry.affected_device ?? '—',
                        conf:
                          pred?.device_confidence !== undefined
                            ? `${(pred.device_confidence * 100).toFixed(0)}%`
                            : '',
                        color: 'text-cyan-300 font-mono font-semibold',
                      },
                      {
                        role: 'Action',
                        word: entry.proposed_action_display ?? entry.proposed_action ?? '—',
                        conf: '',
                        color: 'text-emerald-300',
                      },
                    ]
                    return (
                      <div className="space-y-3">
                        {incidentMsg && (
                          <div className="rounded-lg border border-sail-border/70 bg-sail-surface/80 px-3 py-2">
                            <p className="text-[10px] uppercase tracking-wider text-slate-400">
                              Incident Input
                            </p>
                            <p className="mt-0.5 text-slate-100">{incidentMsg}</p>
                          </div>
                        )}

                        {/* Agent A Encoded Slots */}
                        <div className="overflow-hidden rounded-lg border border-cyan-500/35 bg-sail-surface/60">
                          <div className="flex items-center justify-between border-b border-cyan-500/25 bg-cyan-500/10 px-3 py-2 text-[10px] font-semibold uppercase tracking-wider text-cyan-300">
                            <span>Agent A Encoded Slots</span>
                            <span className="font-mono text-cyan-200">
                              [{digits.join(' | ')}]
                            </span>
                          </div>
                          <div className="divide-y divide-sail-border/50">
                            {digits.map((digit, slotIdx) => {
                              const m = agentASlots[slotIdx]
                              return (
                                <div
                                  key={`a-${slotIdx}`}
                                  className="flex items-center justify-between gap-3 px-3 py-2"
                                >
                                  <div className="flex items-center gap-2.5">
                                    <span className="flex h-6 w-6 items-center justify-center rounded border border-cyan-400/50 bg-cyan-500/15 font-mono text-xs font-bold text-cyan-200">
                                      {digit}
                                    </span>
                                    <span className="font-mono text-[10px] text-slate-400">
                                      Slot {slotIdx + 1} · {m?.role ?? 'Feature'}
                                    </span>
                                  </div>
                                  <span className={`text-[11px] ${m?.color ?? 'text-slate-100'}`}>
                                    {m?.word ?? '—'}
                                  </span>
                                </div>
                              )
                            })}
                          </div>
                        </div>

                        {/* Agent B Decoded Slots */}
                        <div className="overflow-hidden rounded-lg border border-violet-500/35 bg-sail-surface/60">
                          <div className="flex items-center justify-between border-b border-violet-500/25 bg-violet-500/10 px-3 py-2 text-[10px] font-semibold uppercase tracking-wider text-violet-300">
                            <span>Agent B Decoded Slots</span>
                            <span className="font-mono text-amber-300">
                              [{digits.join(' | ')}]
                            </span>
                          </div>
                          <div className="divide-y divide-sail-border/50">
                            {digits.map((digit, slotIdx) => {
                              const m = agentBSlots[slotIdx]
                              return (
                                <div
                                  key={`b-${slotIdx}`}
                                  className="flex items-center justify-between gap-3 px-3 py-2"
                                >
                                  <div className="flex items-center gap-2.5">
                                    <span className="flex h-6 w-6 items-center justify-center rounded border border-violet-400/50 bg-violet-500/15 font-mono text-xs font-bold text-violet-200">
                                      {digit}
                                    </span>
                                    <span className="font-mono text-[10px] text-slate-400">
                                      Slot {slotIdx + 1} · {m?.role ?? 'Decoded'}
                                    </span>
                                  </div>
                                  <div className="text-right">
                                    <p className={`text-xs font-medium ${m?.color ?? 'text-slate-100'}`}>
                                      {m?.word ?? '—'}
                                    </p>
                                    {m?.conf && (
                                      <p className="font-mono text-[10px] text-slate-400">
                                        {m.conf}
                                      </p>
                                    )}
                                  </div>
                                </div>
                              )
                            })}
                          </div>
                        </div>
                      </div>
                    )
                  })()}

                  {entry.record_type === 'approval_decision' && (
                    <p className="text-slate-200">
                      Supervisor <strong>{entry.reviewer}</strong> marked{' '}
                      <code className="font-mono text-cyan-300">{entry.action_id}</code>{' '}
                      as <strong className="uppercase text-amber-300">{entry.approval_status}</strong>.
                      {entry.notes ? ` Notes: ${entry.notes}` : ''}
                    </p>
                  )}

                  {entry.record_type === 'simulation_outcome' && (
                    <p className="text-emerald-300">
                      Simulated host{' '}
                      <strong className="font-mono">{entry.affected_device}</strong>{' '}
                      transitioned{' '}
                      <code className="font-mono">{entry.previous_status}</code> →{' '}
                      <code className="font-mono font-bold">{entry.new_status}</code>{' '}
                      (approved by {String(entry.approved_by ?? 'human_supervisor')}).
                    </p>
                  )}

                  <details className="pt-1">
                    <summary className="cursor-pointer text-[11px] text-slate-500 hover:text-slate-300">
                      Raw JSON Record
                    </summary>
                    <pre className="mt-2 overflow-x-auto rounded-lg bg-sail-surface p-2.5 font-mono text-[10px] text-slate-300">
                      {JSON.stringify(entry, null, 2)}
                    </pre>
                  </details>
                </div>
              ))}
            </div>
          </aside>
        </div>
      )}
    </div>
  )
}
