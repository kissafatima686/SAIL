import { CheckCircle2, Circle, Loader2 } from 'lucide-react'
import { useState } from 'react'
import type { AnalyzeResponse } from '../../services/api'

const PIPELINE_STEPS = [
  { id: 1, code: '01', label: 'Incident Received', group: 'input' as const },
  { id: 2, code: '02', label: 'Agent A Processing', group: 'input' as const },
  { id: 3, code: '03', label: 'Symbolic Signal Generated', group: 'signal' as const },
  { id: 4, code: '04', label: 'Signal Transmitted', group: 'signal' as const },
  { id: 5, code: '05', label: 'Agent B Decoding', group: 'interpretation' as const },
  { id: 6, code: '06', label: 'Threat Assessment Generated', group: 'interpretation' as const },
  { id: 7, code: '07', label: 'Recommendation Prepared', group: 'output' as const },
]

interface CommunicationTimelineProps {
  currentStage: number
  paused: boolean
  session: AnalyzeResponse | null
}

export function CommunicationTimeline({
  currentStage,
  paused,
  session,
}: CommunicationTimelineProps) {
  const [hoveredStepId, setHoveredStepId] = useState<number | null>(null)

  const completedCount =
    currentStage === 0 ? 0 : currentStage >= 7 ? 7 : Math.max(0, currentStage - 1)
  const hoveredStep = PIPELINE_STEPS.find((s) => s.id === hoveredStepId) ?? null

  return (
    <section
      className="sail-panel p-4 space-y-3"
      onMouseLeave={() => setHoveredStepId(null)}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <h3 className="text-xs font-semibold uppercase tracking-widest text-slate-200">
            Communication Pipeline
          </h3>
          <span className="text-[11px] text-slate-500">
            Hover any step to inspect
          </span>
        </div>

        <div className="flex items-center gap-3">
          <div className="hidden sm:block h-1.5 w-28 overflow-hidden rounded-full bg-sail-bg border border-sail-border/70">
            <div
              className="h-full rounded-full bg-emerald-400 transition-all duration-300"
              style={{ width: `${(completedCount / 7) * 100}%` }}
            />
          </div>
          <span className="font-mono text-xs font-semibold text-emerald-300">
            {completedCount} / 7 Completed {paused ? '(Paused)' : ''}
          </span>
        </div>
      </div>

      {/* 7 Interactive Pipeline Steps */}
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-7">
        {PIPELINE_STEPS.map((step) => {
          const isCompleted =
            currentStage > step.id || (currentStage === 7 && step.id === 7)
          const isActive = currentStage === step.id && currentStage < 7
          const isHovered = hoveredStepId === step.id

          return (
            <div
              key={step.id}
              onMouseEnter={() => setHoveredStepId(step.id)}
              onClick={() =>
                setHoveredStepId((prev) => (prev === step.id ? null : step.id))
              }
              className={`cursor-pointer rounded-lg border px-2.5 py-2 transition-all duration-200 ${
                isCompleted
                  ? 'border-emerald-500/50 bg-emerald-500/15 text-emerald-200 shadow-[0_0_12px_-4px_rgba(16,185,129,0.45)]'
                  : isActive
                    ? 'border-cyan-400/60 bg-cyan-500/15 text-cyan-200 shadow-glow-cyan'
                    : 'border-sail-border/60 bg-sail-bg/60 text-slate-500 hover:border-slate-500 hover:text-slate-300'
              } ${isHovered ? 'ring-1 ring-cyan-400/70 -translate-y-0.5' : ''}`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[10px] font-bold">
                  {step.code}
                </span>
                {isCompleted ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                ) : isActive ? (
                  <Loader2
                    className={`h-3.5 w-3.5 text-cyan-400 ${paused ? '' : 'animate-spin'}`}
                  />
                ) : (
                  <Circle className="h-3 w-3 text-slate-600" />
                )}
              </div>
              <p className="mt-1 text-[11px] font-medium leading-tight">
                {step.label}
              </p>
            </div>
          )
        })}
      </div>

      {/* Hover-Revealed Inspector Detail Panel */}
      {hoveredStep && (
        <div className="rounded-xl border border-cyan-500/35 bg-sail-bg/95 p-4 text-xs shadow-panel">
          <div className="mb-2.5 flex items-center justify-between border-b border-sail-border/60 pb-2">
            <span className="font-mono text-[11px] font-bold text-cyan-300">
              {hoveredStep.code} · {hoveredStep.label}
            </span>
            <span className="font-mono text-[10px] uppercase text-slate-400">
              {hoveredStep.group === 'input'
                ? 'Original Input'
                : hoveredStep.group === 'signal'
                  ? 'Encoded Signal'
                  : hoveredStep.group === 'interpretation'
                    ? 'Receiver Interpretation'
                    : 'Final Output'}
            </span>
          </div>

          {!session ? (
            <p className="text-slate-400">
              Run an analysis below to inspect live telemetry, encoded symbols,
              Agent B&apos;s neural interpretation, and the final recommendation.
            </p>
          ) : hoveredStep.group === 'input' ? (
            <div className="space-y-2.5">
              <p className="text-slate-200">
                <span className="text-slate-400">Input ({session.input_mode.replace(/_/g, ' ')}): </span>
                {session.incident_text || 'Simulated scenario preset'}
              </p>
              <div className="grid gap-2 sm:grid-cols-4">
                {[
                  ['Event ID', session.original_event.event_id],
                  ['Device', session.original_event.device_id],
                  ['Failed Logins', String(session.original_event.failed_logins)],
                  ['Req / Min', session.original_event.requests_per_minute.toFixed(1)],
                  ['Data Transfer', `${session.original_event.data_transfer_mb.toFixed(1)} MB`],
                  ['Conn Freq', session.original_event.connection_frequency.toFixed(1)],
                  ['Hour', `${session.original_event.hour_of_day}:00`],
                  ['Anomaly Score', session.anomaly_result.anomaly_score.toFixed(3)],
                ].map(([k, v]) => (
                  <div key={k} className="rounded bg-sail-panel/80 px-2.5 py-1.5">
                    <span className="text-[10px] text-slate-400">{k}: </span>
                    <span className="font-mono font-semibold text-slate-100">{v}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : hoveredStep.group === 'signal' ? (
            <div className="grid gap-2.5 sm:grid-cols-4">
              <div className="rounded bg-sail-panel/80 p-2.5">
                <p className="text-[10px] text-slate-400">Symbolic Sequence</p>
                <p className="mt-0.5 font-mono text-sm font-bold text-amber-300">
                  {session.formatted_message}
                </p>
              </div>
              <div className="rounded bg-sail-panel/80 p-2.5">
                <p className="text-[10px] text-slate-400">Vocab / Length</p>
                <p className="mt-0.5 font-mono font-semibold text-slate-100">
                  V=16 · L={session.transmitted_symbols.length} (2.0 B)
                </p>
              </div>
              <div className="rounded bg-sail-panel/80 p-2.5">
                <p className="text-[10px] text-slate-400">Latency</p>
                <p className="mt-0.5 font-mono font-semibold text-slate-100">
                  {session.channel_latency_ms.toFixed(4)} ms
                </p>
              </div>
              <div className="rounded bg-sail-panel/80 p-2.5">
                <p className="text-[10px] text-slate-400">Model Version</p>
                <p className="mt-0.5 font-mono font-semibold text-slate-100">
                  {session.model_version}
                </p>
              </div>
            </div>
          ) : hoveredStep.group === 'interpretation' ? (
            <div className="grid gap-2.5 sm:grid-cols-3">
              {[
                {
                  label: 'Predicted Threat',
                  value: session.decoded_prediction.predicted_threat.replace(/_/g, ' '),
                  conf: session.decoded_prediction.threat_confidence,
                },
                {
                  label: 'Predicted Risk',
                  value: session.decoded_prediction.predicted_risk.toUpperCase(),
                  conf: session.decoded_prediction.risk_confidence,
                },
                {
                  label: 'Predicted Device',
                  value: session.decoded_prediction.predicted_device,
                  conf: session.decoded_prediction.device_confidence,
                },
              ].map((head) => (
                <div key={head.label} className="rounded bg-sail-panel/80 p-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] text-slate-400">{head.label}</span>
                    <span className="font-mono text-[10px] text-violet-300">
                      {(head.conf * 100).toFixed(1)}%
                    </span>
                  </div>
                  <p className="mt-0.5 font-mono font-bold text-slate-100">{head.value}</p>
                  <div className="mt-1.5 h-1 w-full overflow-hidden rounded-full bg-sail-bg">
                    <div
                      className="h-full rounded-full bg-violet-400"
                      style={{ width: `${Math.round(head.conf * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="grid gap-2.5 sm:grid-cols-2">
              <div className="rounded bg-sail-panel/80 p-2.5">
                <p className="text-[10px] text-slate-400">Recommended Defensive Action</p>
                <p className="mt-0.5 font-semibold text-emerald-300">
                  {session.recommendation.action_display}
                </p>
                <p className="mt-1 text-slate-300">{session.recommendation.rationale}</p>
              </div>
              <div className="rounded bg-sail-panel/80 p-2.5">
                <p className="text-[10px] text-slate-400">Approval Gateway Status</p>
                <p className="mt-0.5 font-mono font-bold uppercase text-amber-300">
                  {session.recommendation.approval_status} · {session.recommendation.execution_status}
                </p>
                <p className="mt-1 text-slate-400">
                  {session.recommendation.requires_approval
                    ? 'Requires explicit human supervisor approval.'
                    : 'No consequential action required.'}
                </p>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
