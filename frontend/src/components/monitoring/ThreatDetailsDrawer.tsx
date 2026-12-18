import { CheckCircle2, MessageSquare, Radio, SearchCheck, ShieldAlert, X, XCircle } from 'lucide-react'
import { useState } from 'react'
import {
  submitApprovalDecision,
  type ApprovalRequestItem,
  type LoggedCommunicationItem,
} from '../../services/api'

interface ThreatDetailsDrawerProps {
  item: LoggedCommunicationItem | null
  approvalReq: ApprovalRequestItem | null
  onClose: () => void
  onDecisionCompleted: () => void
}

export function ThreatDetailsDrawer({
  item,
  approvalReq,
  onClose,
  onDecisionCompleted,
}: ThreatDetailsDrawerProps) {
  const [busy, setBusy] = useState(false)
  const [feedback, setFeedback] = useState<string | null>(null)

  if (!item) return null

  const orig = item.original_event_summary ?? {}
  const status = approvalReq?.approval_status ?? item.approval_status
  const execStatus = approvalReq?.execution_status ?? item.execution_status
  const canDecide =
    approvalReq !== null &&
    (status === 'pending' || status === 'review_requested')

  const handleDecision = async (decision: 'approve' | 'reject' | 'review') => {
    if (!approvalReq) return
    setBusy(true)
    setFeedback(null)
    try {
      await submitApprovalDecision(
        approvalReq.action_id,
        decision,
        `Supervisor ${decision} via Threat Monitoring drawer`,
      )
      setFeedback(`Action ${approvalReq.action_id} marked as ${decision.toUpperCase()}.`)
      onDecisionCompleted()
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : 'Decision failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/65 backdrop-blur-sm">
      <div className="fixed inset-0" onClick={onClose} aria-hidden="true" />
      <aside className="relative z-10 flex h-full w-full max-w-lg flex-col border-l border-sail-border bg-sail-surface shadow-panel">
        <div className="flex items-center justify-between border-b border-sail-border/80 px-5 py-4">
          <div>
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-cyan-400" />
              <h3 className="font-mono text-sm font-bold text-slate-100">
                {item.event_id}
              </h3>
              <span className="rounded bg-sail-panel px-2 py-0.5 font-mono text-[10px] text-slate-300">
                {item.affected_device}
              </span>
            </div>
            <p className="mt-0.5 text-[11px] text-slate-400">
              {new Date(item.timestamp).toLocaleString()} · {item.model_version}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close threat details"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-sail-panel hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-5 text-xs">
          {/* 1. User Input Message */}
          <div className="rounded-xl border border-sail-border/80 bg-sail-bg/70 p-4">
            <span className="flex items-center gap-1.5 font-semibold text-slate-200">
              <MessageSquare className="h-4 w-4 text-cyan-400" />
              Reported Incident Message
            </span>
            <p className="mt-2 text-xs leading-relaxed text-slate-100">
              {String(orig.incident_text ?? '').trim() ||
                `${item.decoded_prediction.predicted_threat.replace(/_/g, ' ')} detected on ${item.affected_device}`}
            </p>
          </div>

          {/* 2. Agent A Encoded Signal + Actual Decoded Meaning */}
          <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/5 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-1.5 font-semibold text-cyan-300">
                <Radio className="h-4 w-4" />
                Agent Encoded Signal &amp; Decoded Meaning
              </span>
              <span className="font-mono text-[10px] text-slate-400">
                {item.message_id}
              </span>
            </div>

            <p className="font-mono text-lg font-bold text-amber-300">
              [{item.encoded_message.join(' | ')}]
            </p>

            <p className="rounded-lg border border-violet-500/30 bg-violet-500/10 px-3 py-2 text-[11px] leading-relaxed text-violet-100">
              <strong>Meaning (Agent B):</strong>{' '}
              <span className="uppercase font-semibold text-amber-300">
                {item.decoded_prediction.predicted_risk}
              </span>{' '}
              risk{' '}
              <strong className="capitalize">
                {item.decoded_prediction.predicted_threat.replace(/_/g, ' ')}
              </strong>{' '}
              on{' '}
              <strong className="font-mono text-cyan-300">
                {item.decoded_prediction.predicted_device}
              </strong>{' '}
              ({(item.confidence * 100).toFixed(1)}% confidence).
            </p>

            <div className="grid grid-cols-2 gap-2">
              <div className="rounded bg-sail-bg/70 p-2.5">
                <p className="text-[10px] text-slate-400">Decoded Threat</p>
                <p className="mt-0.5 font-semibold capitalize text-slate-100">
                  {item.decoded_prediction.predicted_threat.replace(/_/g, ' ')}
                </p>
              </div>
              <div className="rounded bg-sail-bg/70 p-2.5">
                <p className="text-[10px] text-slate-400">Predicted Risk</p>
                <p className="mt-0.5 font-mono font-bold uppercase text-amber-300">
                  {item.decoded_prediction.predicted_risk}
                </p>
              </div>
              <div className="rounded bg-sail-bg/70 p-2.5">
                <p className="text-[10px] text-slate-400">Affected Device</p>
                <p className="mt-0.5 font-mono font-semibold text-slate-100">
                  {item.decoded_prediction.predicted_device}
                </p>
              </div>
              <div className="rounded bg-sail-bg/70 p-2.5">
                <p className="text-[10px] text-slate-400">Confidence</p>
                <p className="mt-0.5 font-mono font-semibold text-violet-300">
                  {(item.confidence * 100).toFixed(1)}%
                </p>
              </div>
            </div>
          </div>

          {/* Original Telemetry (Monitoring Layer Only) */}
          <div className="rounded-xl border border-sail-border/80 bg-sail-bg/70 p-4">
            <p className="mb-2.5 font-semibold text-slate-200">
              Original Event Telemetry (Monitoring Layer Only)
            </p>
            <div className="grid grid-cols-2 gap-2">
              {[
                ['Failed Logins', orig.failed_logins],
                ['Requests / Min', orig.requests_per_minute],
                ['Data Transfer (MB)', orig.data_transfer_mb],
                ['Unusual Access', orig.unusual_access],
                ['Conn. Frequency', orig.connection_frequency],
                ['Hour / Duration', `${orig.hour_of_day ?? '—'}h · ${orig.event_duration ?? '—'}s`],
              ].map(([label, val]) => (
                <div key={String(label)} className="rounded bg-sail-panel/60 px-2.5 py-2">
                  <p className="text-[10px] text-slate-400">{String(label)}</p>
                  <p className="mt-0.5 font-mono text-slate-100">
                    {val !== undefined && val !== null ? String(val) : '—'}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Proposed Solution & Approval Status */}
          <div className="rounded-xl border border-sail-border/80 bg-sail-bg/70 p-4 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-slate-200">
                Recommended Defensive Action
              </span>
              <span className="rounded border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] uppercase text-amber-300">
                {status} · {execStatus}
              </span>
            </div>
            <p className="text-sm font-bold text-emerald-300">
              {item.proposed_action_display}
            </p>
            {item.solution_reason && (
              <p className="text-slate-300">{item.solution_reason}</p>
            )}

            {feedback && (
              <div className="rounded-lg border border-cyan-500/35 bg-cyan-500/10 p-2.5 text-[11px] text-cyan-200">
                {feedback}
              </div>
            )}

            {canDecide && (
              <div className="flex flex-wrap gap-2 pt-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleDecision('approve')}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Approve (Simulated)
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleDecision('reject')}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-red-500/40 bg-red-500/15 px-3 py-1.5 text-xs font-semibold text-red-300 hover:bg-red-500/25 disabled:opacity-50"
                >
                  <XCircle className="h-3.5 w-3.5" />
                  Reject
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleDecision('review')}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-500/20 disabled:opacity-50"
                >
                  <SearchCheck className="h-3.5 w-3.5" />
                  Review
                </button>
              </div>
            )}
          </div>
        </div>
      </aside>
    </div>
  )
}
