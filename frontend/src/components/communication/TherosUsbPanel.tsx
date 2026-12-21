import {
  AlertTriangle,
  CheckCircle2,
  FileWarning,
  RefreshCw,
  Usb,
} from 'lucide-react'
import type { UsbStatusResponse } from '../../services/api'

interface TherosUsbPanelProps {
  usbStatus: UsbStatusResponse | null
  busy: boolean
  resolutionMsg: string | null
  onRefresh: () => void
}

export function TherosUsbPanel({
  usbStatus,
  busy,
  resolutionMsg,
  onRefresh,
}: TherosUsbPanelProps) {
  const drives = usbStatus?.drives ?? []
  const findings = usbStatus?.findings ?? []
  const alarmActive = Boolean(usbStatus?.alarm_active)

  return (
    <section
      className={`sail-panel p-5 space-y-4 transition-colors ${
        alarmActive ? 'border-red-500/80 bg-red-950/20' : 'border-emerald-500/25'
      }`}
    >
      {/* Header Row */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span
            className={`flex h-9 w-9 items-center justify-center rounded-xl border ${
              alarmActive
                ? 'border-red-500 bg-red-500/20 text-red-400 animate-pulse'
                : 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
            }`}
          >
            <Usb className="h-4 w-4" />
          </span>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-sm font-bold text-slate-100">
                Theros — USB Sentinel &amp; Auto-Resolver
              </h3>
              {alarmActive && (
                <span className="rounded-full border border-red-500 bg-red-500/20 px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-red-300 animate-pulse">
                  {busy
                    ? 'THEROS CLEANING USB...'
                    : `RED ALARM · AUTO-RESOLVING (${findings.length})`}
                </span>
              )}
            </div>
            <p className="text-[11px] text-slate-400">
              {drives.length > 0
                ? drives.map((d) => `${d.drive} (${d.label})`).join(' · ')
                : 'Plug in a removable USB drive — Theros scans & cleans automatically.'}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-2.5 py-1.5 text-xs text-slate-300 hover:border-cyan-500/40"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Scan USB
        </button>
      </div>

      {/* Auto-Resolution Confirmation */}
      {resolutionMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/45 bg-emerald-500/15 px-3.5 py-2.5 text-xs font-medium text-emerald-200">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
          <span>{resolutionMsg}</span>
        </div>
      )}

      {/* Clean Bullet-Point Attack Breakdown */}
      {findings.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-red-300">
            <AlertTriangle className="h-4 w-4 text-red-400" />
            Detected USB Attack Details ({findings.length})
          </div>

          <div className="grid gap-3 lg:grid-cols-2">
            {findings.map((f) => (
              <div
                key={f.file_path}
                className="rounded-xl border border-red-500/50 bg-[#1a0a0e] p-4 space-y-3 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-red-500/25 pb-2">
                  <div className="flex items-center gap-2">
                    <FileWarning className="h-4 w-4 text-red-400" />
                    <span className="font-bold text-red-100">{f.attack_name}</span>
                  </div>
                  <span className="rounded-full border border-red-500/60 bg-red-500/20 px-2 py-0.5 font-mono text-[10px] font-bold uppercase text-red-200">
                    {f.risk_level} · {f.severity_score}/10
                  </span>
                </div>

                <ul className="list-disc space-y-1.5 pl-4 text-[11px] leading-relaxed text-slate-200">
                  <li>
                    <strong className="text-red-300">Directory / File:</strong>{' '}
                    <code className="font-mono text-amber-200">{f.file_path}</code> ({f.file_size_bytes} B)
                  </li>
                  <li>
                    <strong className="text-red-300">Category:</strong>{' '}
                    <span className="capitalize text-cyan-200">
                      {f.mapped_threat_type.replace(/_/g, ' ')}
                    </span>
                  </li>
                  <li>
                    <strong className="text-red-300">Signature:</strong>{' '}
                    <code className="font-mono text-amber-300">{f.signature}</code>
                  </li>
                  <li>
                    <strong className="text-red-300">Behavior:</strong> {f.behavior}
                  </li>
                  <li>
                    <strong className="text-red-300">Impact:</strong> {f.potential_impact}
                  </li>
                  <li className="text-emerald-200">
                    <strong className="text-emerald-300">Theros Action:</strong>{' '}
                    {f.theros_remediation}
                  </li>
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  )
}
