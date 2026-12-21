import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  FolderLock,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  X,
} from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import {
  deleteQuarantinedFile,
  fetchUsbStatus,
  quarantineUsbThreats,
  type UsbQuarantineRecord,
  type UsbStatusResponse,
} from '../services/api'

const FALLBACK_THREAT_META: Record<
  string,
  {
    risk_level: string
    severity_score: number
    signature: string
    causes: string[]
    impacts: string[]
    remediation: string
  }
> = {
  TROJAN_HORSE: {
    risk_level: 'critical',
    severity_score: 9.6,
    signature: 'SAIL-TEST-SIGNATURE:TROJAN_HORSE',
    causes: [
      'Disguised executable or dropper file copied onto a removable USB drive.',
      'Attempts unauthorized privilege escalation and hidden background execution.',
    ],
    impacts: [
      'Unauthorized access to restricted files and system settings.',
      'Hidden backdoor persistence and credential compromise.',
    ],
    remediation:
      'Isolated from USB drive, revoked execution path, and locked in SAIL Quarantine Vault by Theros.',
  },
  INFO_RETRIEVAL: {
    risk_level: 'critical',
    severity_score: 9.4,
    signature: 'SAIL-TEST-SIGNATURE:INFO_RETRIEVAL',
    causes: [
      'Info-stealer script triggered via removable USB media.',
      'Scans local folders, documents, and browser tokens for covert staging.',
    ],
    impacts: [
      'Confidential document theft and password/token leakage.',
      'Unauthorized outbound data exfiltration.',
    ],
    remediation:
      'Blocked data staging and moved payload off USB into SAIL Quarantine Vault by Theros.',
  },
  AUTORUN_WORM: {
    risk_level: 'high',
    severity_score: 8.5,
    signature: 'SAIL-TEST-SIGNATURE:AUTORUN_WORM',
    causes: [
      'Self-replicating USB worm attempting automatic execution on drive plug-in.',
      'Tries to copy itself across connected drives and neighboring hosts.',
    ],
    impacts: [
      'Rapid lateral spread across workstations on the network.',
      'Abnormal outbound socket activity and degraded system stability.',
    ],
    remediation:
      'Disabled autorun vector and quarantined worm file off USB by Theros.',
  },
  RANSOMWARE_PATTERN: {
    risk_level: 'critical',
    severity_score: 9.8,
    signature: 'SAIL-TEST-SIGNATURE:RANSOMWARE_PATTERN',
    causes: [
      'High-frequency file-enumeration and encryption payload carried on USB.',
      'Rapid burst write patterns targeting user documents.',
    ],
    impacts: [
      'Mass file lockout and irreversible data loss without backups.',
      'Severe workstation and server service disruption.',
    ],
    remediation:
      'Halted burst pattern and locked payload in SAIL Quarantine Vault by Theros.',
  },
}

export function Quarantine() {
  const [status, setStatus] = useState<UsbStatusResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [selected, setSelected] = useState<UsbQuarantineRecord | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setErrorMsg(null)
    try {
      const data = await fetchUsbStatus()
      setStatus(data)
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

  const handleQuarantineNow = async (drive?: string) => {
    setBusy(true)
    setMessage(null)
    setErrorMsg(null)
    try {
      const res = await quarantineUsbThreats(drive)
      setMessage(`Theros quarantined ${res.quarantined_count} file(s) into SAIL/quarantine/.`)
      await loadData()
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Quarantine failed')
    } finally {
      setBusy(false)
    }
  }

  const handleDelete = async (qpath: string) => {
    setBusy(true)
    setMessage(null)
    setErrorMsg(null)
    try {
      await deleteQuarantinedFile(qpath)
      if (selected?.quarantine_path === qpath) setSelected(null)
      setMessage('Quarantined file deleted permanently.')
      await loadData()
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Delete failed')
    } finally {
      setBusy(false)
    }
  }

  const drives = status?.drives ?? []
  const history = status?.quarantine_history ?? []
  const activeFindings = status?.findings ?? []

  const getDetailMeta = (item: UsbQuarantineRecord) => {
    const fb = FALLBACK_THREAT_META[item.threat_key] ?? FALLBACK_THREAT_META.TROJAN_HORSE
    return {
      risk: item.risk_level ?? fb.risk_level,
      severity: item.severity_score ?? fb.severity_score,
      signature: item.signature ?? fb.signature,
      causes: item.behavior ? [item.behavior, ...fb.causes.slice(1)] : fb.causes,
      impacts: item.potential_impact
        ? [item.potential_impact]
        : fb.impacts,
      remediation: item.theros_remediation ?? fb.remediation,
    }
  }

  return (
    <div className="space-y-6">
      {/* Top Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/35 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-emerald-300">
          <FolderLock className="h-3 w-3" />
          THEROS QUARANTINE VAULT · {history.length} FILES
        </span>

        <div className="flex flex-wrap items-center gap-2">
          {activeFindings.length > 0 && (
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleQuarantineNow(drives[0]?.drive)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-red-500 disabled:opacity-50"
            >
              <ShieldAlert className="h-3.5 w-3.5" />
              Quarantine {activeFindings.length} Active USB Threat(s)
            </button>
          )}
          <button
            type="button"
            onClick={() => void loadData()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs text-slate-200 hover:border-cyan-500/40"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {message && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/15 px-4 py-3 text-xs text-emerald-200">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          {message}
        </div>
      )}

      {errorMsg && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          {errorMsg}
        </div>
      )}

      {/* Quarantined Files Table */}
      <section className="sail-panel overflow-hidden">
        <div className="flex items-center justify-between border-b border-sail-border/70 px-5 py-3">
          <span className="flex items-center gap-2 text-xs font-semibold text-slate-200">
            <FolderLock className="h-4 w-4 text-emerald-400" />
            Quarantined Files ({history.length})
          </span>
          <span className="font-mono text-[11px] text-slate-400">
            Vault: SAIL/quarantine/
          </span>
        </div>

        {history.length === 0 ? (
          <div className="px-6 py-12 text-center text-xs text-slate-400">
            No files in quarantine yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-sail-border/70 bg-sail-bg/60 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-3">Infection Type</th>
                  <th className="px-4 py-3">Original USB Path</th>
                  <th className="px-4 py-3">Quarantine File</th>
                  <th className="px-4 py-3">Resolved By</th>
                  <th className="px-4 py-3">Time</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sail-border/50">
                {history.map((item, idx) => {
                  const fileName =
                    item.quarantine_path.split(/[/\\]/).pop() ?? item.quarantine_path
                  return (
                    <tr
                      key={`${item.quarantine_path}-${idx}`}
                      onClick={() => setSelected(item)}
                      className="cursor-pointer hover:bg-sail-panel/60"
                    >
                      <td className="px-4 py-3 font-semibold text-red-300">
                        {item.attack_name}
                      </td>
                      <td className="px-4 py-3 font-mono text-amber-200">
                        {item.original_path}
                      </td>
                      <td
                        className="max-w-xs truncate px-4 py-3 font-mono text-slate-300"
                        title={item.quarantine_path}
                      >
                        {fileName}
                      </td>
                      <td className="px-4 py-3 text-emerald-300">
                        {item.resolved_by}
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-400">
                        {new Date(item.timestamp).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex items-center gap-2">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation()
                              setSelected(item)
                            }}
                            className="inline-flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-1 text-[11px] font-medium text-cyan-300 hover:bg-cyan-500/20"
                          >
                            <Eye className="h-3 w-3" />
                            Details
                          </button>
                          <button
                            type="button"
                            disabled={busy}
                            onClick={(e) => {
                              e.stopPropagation()
                              void handleDelete(item.quarantine_path)
                            }}
                            className="inline-flex items-center gap-1 rounded-md border border-red-500/35 bg-red-500/10 px-2.5 py-1 text-[11px] font-medium text-red-300 hover:bg-red-500/20 disabled:opacity-40"
                          >
                            <Trash2 className="h-3 w-3" />
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Right-Side Slide-Over Infection Details Drawer */}
      {selected && (() => {
        const meta = getDetailMeta(selected)
        const vaultDir = selected.quarantine_path.replace(/[/\\][^/\\]+$/, '')
        return (
          <div className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-sm">
            <div
              className="fixed inset-0"
              onClick={() => setSelected(null)}
              aria-hidden="true"
            />
            <aside className="relative z-10 flex h-full w-full max-w-lg flex-col border-l border-sail-border bg-sail-surface shadow-panel">
              <div className="flex items-start justify-between gap-3 border-b border-sail-border/80 px-5 py-4">
                <div>
                  <span className="inline-flex items-center gap-1 rounded-full border border-red-500/50 bg-red-500/15 px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase text-red-300">
                    <AlertTriangle className="h-3 w-3" />
                    {meta.risk} · {meta.severity}/10
                  </span>
                  <h3 className="mt-1.5 text-base font-bold text-slate-100">
                    {selected.attack_name}
                  </h3>
                  <p className="mt-0.5 font-mono text-[11px] text-slate-400">
                    {new Date(selected.timestamp).toLocaleString()}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setSelected(null)}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-sail-panel hover:text-white"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              <div className="flex-1 space-y-4 overflow-y-auto p-5 text-xs">
                {/* File & Directory Details */}
                <div className="rounded-xl border border-sail-border/80 bg-sail-bg/75 p-4 space-y-2">
                  <p className="font-semibold text-cyan-300">File &amp; Directory Info</p>
                  <ul className="space-y-1.5 text-[11px] text-slate-200">
                    <li>
                      <strong className="text-slate-400">Original USB Path:</strong>{' '}
                      <code className="font-mono text-amber-200 break-all">
                        {selected.original_path}
                      </code>
                    </li>
                    <li>
                      <strong className="text-slate-400">Quarantine Directory:</strong>{' '}
                      <code className="font-mono text-emerald-200 break-all">
                        {vaultDir}
                      </code>
                    </li>
                    <li>
                      <strong className="text-slate-400">Quarantine File:</strong>{' '}
                      <code className="font-mono text-slate-100 break-all">
                        {selected.quarantine_path.split(/[/\\]/).pop()}
                      </code>
                    </li>
                    <li>
                      <strong className="text-slate-400">Signature:</strong>{' '}
                      <code className="font-mono text-cyan-300 break-all">
                        {meta.signature}
                      </code>
                    </li>
                    {selected.file_size_bytes !== undefined && (
                      <li>
                        <strong className="text-slate-400">File Size:</strong>{' '}
                        <span className="font-mono text-slate-100">
                          {selected.file_size_bytes} Bytes
                        </span>
                      </li>
                    )}
                    <li>
                      <strong className="text-slate-400">Drive:</strong>{' '}
                      <span className="font-mono text-slate-100">{selected.drive}</span>
                    </li>
                  </ul>
                </div>

                {/* Causes & Behavior */}
                <div className="rounded-xl border border-sail-border/80 bg-sail-bg/75 p-4">
                  <p className="font-semibold text-amber-300">Causes &amp; Behavior</p>
                  <ul className="mt-2 list-disc space-y-1.5 pl-4 text-slate-200">
                    {meta.causes.map((c) => (
                      <li key={c}>{c}</li>
                    ))}
                  </ul>
                </div>

                {/* Potential Impacts */}
                <div className="rounded-xl border border-red-500/35 bg-red-500/10 p-4">
                  <p className="font-semibold text-red-300">Potential Impact</p>
                  <ul className="mt-2 list-disc space-y-1.5 pl-4 text-red-100">
                    {meta.impacts.map((imp) => (
                      <li key={imp}>{imp}</li>
                    ))}
                  </ul>
                </div>

                {/* Theros Action / Resolution */}
                <div className="rounded-xl border border-emerald-500/35 bg-emerald-500/10 p-4">
                  <p className="flex items-center gap-1.5 font-semibold text-emerald-300">
                    <ShieldCheck className="h-4 w-4" />
                    Theros Action &amp; Resolution
                  </p>
                  <ul className="mt-2 list-disc space-y-1.5 pl-4 text-emerald-100">
                    <li>{meta.remediation}</li>
                    <li>Resolved automatically by {selected.resolved_by}.</li>
                  </ul>
                </div>
              </div>
            </aside>
          </div>
        )
      })()}
    </div>
  )
}
