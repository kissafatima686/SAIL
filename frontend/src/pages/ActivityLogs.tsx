import {
  Download,
  Eye,
  FileJson,
  FileSpreadsheet,
  Lock,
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

function downloadFile(filename: string, content: string, mime: string) {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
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

  const handleExportJson = () => {
    downloadFile(
      `sail_audit_logs_${new Date().toISOString().slice(0, 10)}.json`,
      JSON.stringify(filtered, null, 2),
      'application/json',
    )
  }

  const handleExportCsv = () => {
    const headers = [
      'timestamp',
      'record_type',
      'event_id',
      'message_id',
      'affected_device',
      'encoded_message',
      'predicted_threat',
      'predicted_risk',
      'confidence',
      'proposed_action',
      'approval_status',
      'execution_status',
    ]
    const rows = filtered.map((r) => [
      r.timestamp ?? '',
      r.record_type ?? '',
      r.event_id ?? '',
      r.message_id ?? r.action_id ?? '',
      r.affected_device ?? '',
      r.encoded_message ? `[${r.encoded_message.join(' ')}]` : '',
      r.decoded_prediction?.predicted_threat ?? '',
      r.decoded_prediction?.predicted_risk ?? '',
      r.confidence ?? '',
      r.proposed_action ?? '',
      r.approval_status ?? '',
      r.execution_status ?? '',
    ])
    const csv = [
      headers.join(','),
      ...rows.map((row) =>
        row.map((cell) => `"${String(cell).replace(/"/g, '""')}"`).join(','),
      ),
    ].join('\n')
    downloadFile(
      `sail_audit_logs_${new Date().toISOString().slice(0, 10)}.csv`,
      csv,
      'text/csv;charset=utf-8',
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <section className="sail-panel flex flex-wrap items-center justify-between gap-4 p-5">
        <div>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/35 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-emerald-300">
              <Lock className="h-3 w-3" />
              APPEND-ONLY AUDIT LOG (IMMUTABLE)
            </span>
            {summary && (
              <span className="font-mono text-xs text-slate-400">
                {summary.total_records} total records · {summary.total_communications} exchanges
              </span>
            )}
          </div>
          <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-100">
            System Activity &amp; Communication Logs
          </h2>
          <p className="text-xs text-slate-400">
            Review every event, agent interaction, prediction, proposed solution,
            and human-supervised decision.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleExportCsv}
            disabled={filtered.length === 0}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-cyan-500/40 disabled:opacity-40"
          >
            <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-400" />
            Export CSV
          </button>
          <button
            type="button"
            onClick={handleExportJson}
            disabled={filtered.length === 0}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-violet-500/40 disabled:opacity-40"
          >
            <FileJson className="h-3.5 w-3.5 text-violet-400" />
            Export JSON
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
      </section>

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
          <span className="flex items-center gap-1 text-[11px] text-slate-500">
            <Download className="h-3 w-3" />
            Read-only · No delete/edit allowed
          </span>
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
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Event ID</th>
                  <th className="px-4 py-3">Activity Type</th>
                  <th className="px-4 py-3">Input / Signal</th>
                  <th className="px-4 py-3">Output / Proposed Solution</th>
                  <th className="px-4 py-3">Status</th>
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
                    <td className="px-4 py-3 font-mono text-cyan-200">
                      {rec.encoded_message
                        ? `[${rec.encoded_message.join(', ')}]`
                        : rec.affected_device ?? '—'}
                    </td>
                    <td className="max-w-xs truncate px-4 py-3 text-slate-200">
                      {rec.proposed_action_display ??
                        rec.proposed_action ??
                        (rec.new_status ? `${rec.previous_status} → ${rec.new_status}` : rec.error ?? '—')}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-300">
                      {rec.approval_status ?? rec.execution_status ?? 'recorded'}
                    </td>
                    <td className="px-4 py-3 text-right">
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
              <div>
                <h3 className="font-mono text-sm font-bold text-slate-100">
                  Audit Inspector {storyEventId ? `· ${storyEventId}` : ''}
                </h3>
                <p className="text-[11px] text-slate-400">
                  Chronological recorded events from logs/audit_log.jsonl
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedRecord(null)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-sail-panel hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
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

                  {entry.record_type === 'communication' && (
                    <div className="space-y-1.5">
                      <p className="text-slate-300">
                        <strong className="text-cyan-300">Agent A</strong> sent
                        learned signal{' '}
                        <code className="font-mono font-bold text-cyan-200">
                          [{entry.encoded_message?.join(', ')}]
                        </code>{' '}
                        to <strong className="text-violet-300">Agent B</strong>{' '}
                        (model <code className="font-mono">{entry.model_version}</code>).
                      </p>
                      <p className="text-slate-300">
                        <strong className="text-violet-300">Agent B</strong>{' '}
                        decoded:{' '}
                        <span className="font-semibold text-slate-100">
                          {entry.decoded_prediction?.predicted_threat?.replace(/_/g, ' ')}
                        </span>{' '}
                        / <span className="uppercase text-amber-300">{entry.decoded_prediction?.predicted_risk}</span>{' '}
                        on <span className="font-mono">{entry.affected_device}</span>{' '}
                        ({((entry.confidence ?? 0) * 100).toFixed(1)}% conf).
                      </p>
                      <p className="text-emerald-300">
                        <strong>Proposed Solution:</strong>{' '}
                        {entry.proposed_action_display} — {entry.solution_reason}
                      </p>
                    </div>
                  )}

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
