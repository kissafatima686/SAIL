import { ArrowUpRight, Radio } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { OverviewResponse } from '../../services/api'

interface RecentActivityTableProps {
  communications: OverviewResponse['recent_communications']
}

const RISK_BADGE: Record<string, string> = {
  low: 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300',
  medium: 'border-amber-500/35 bg-amber-500/10 text-amber-300',
  high: 'border-orange-500/35 bg-orange-500/10 text-orange-300',
  critical: 'border-red-500/35 bg-red-500/10 text-red-300',
}

export function RecentActivityTable({
  communications,
}: RecentActivityTableProps) {
  return (
    <section className="sail-panel overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-sail-border/70 px-5 py-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">
            Recent Agent Communications & Detections
          </h3>
          <p className="text-xs text-slate-400">
            Live records from append-only audit log (`logs/audit_log.jsonl`)
          </p>
        </div>
        <Link
          to="/logs"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-cyan-400 hover:text-cyan-300"
        >
          Open Full Audit Logs
          <ArrowUpRight className="h-3.5 w-3.5" />
        </Link>
      </div>

      {communications.length === 0 ? (
        <div className="flex flex-col items-center justify-center px-6 py-10 text-center">
          <div className="flex h-11 w-11 items-center justify-center rounded-full border border-cyan-500/30 bg-cyan-500/10 text-cyan-400">
            <Radio className="h-5 w-5" />
          </div>
          <p className="mt-3 text-sm font-medium text-slate-200">
            No agent communications recorded yet
          </p>
          <p className="mt-1 max-w-md text-xs text-slate-400">
            Run an incident in the Agent Communication Lab (or Option 6 in{' '}
            <code className="font-mono text-cyan-300">main.py</code>) to see
            real learned symbolic exchanges appear here.
          </p>
          <Link
            to="/communication"
            className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-cyan-500/20 px-3.5 py-2 text-xs font-semibold text-cyan-300 border border-cyan-500/40 hover:bg-cyan-500/30"
          >
            Start New Analysis
            <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-sail-border/70 bg-sail-bg/60 text-[11px] uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">Event ID</th>
                <th className="px-4 py-3">Device</th>
                <th className="px-4 py-3">Predicted Threat</th>
                <th className="px-4 py-3">Risk</th>
                <th className="px-4 py-3">Signal</th>
                <th className="px-4 py-3">Approval</th>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3 text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sail-border/50">
              {communications.slice(0, 8).map((c) => {
                const risk = c.decoded_prediction?.predicted_risk ?? 'low'
                const threat = c.decoded_prediction?.predicted_threat ?? 'unknown'
                return (
                  <tr
                    key={c.message_id}
                    className="transition-colors hover:bg-sail-panel/60"
                  >
                    <td className="px-4 py-3 font-mono font-medium text-cyan-300">
                      {c.event_id}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-200">
                      {c.affected_device}
                    </td>
                    <td className="px-4 py-3 text-slate-200">
                      {threat.replace(/_/g, ' ')}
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
                      [{c.encoded_message.join(', ')}]
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-300">
                      {c.approval_status}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400">
                      {new Date(c.timestamp).toLocaleTimeString()}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        to={`/logs?event_id=${encodeURIComponent(c.event_id)}`}
                        className="inline-flex items-center gap-1 font-medium text-cyan-400 hover:text-cyan-300"
                      >
                        Inspect
                        <ArrowUpRight className="h-3.5 w-3.5" />
                      </Link>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
