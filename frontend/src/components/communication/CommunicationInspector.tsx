import { useState } from 'react'
import type { AnalyzeResponse } from '../../services/api'

interface CommunicationInspectorProps {
  session: AnalyzeResponse | null
}

type InspectorTab = 'input' | 'signal' | 'interpretation' | 'output'

export function CommunicationInspector({ session }: CommunicationInspectorProps) {
  const [tab, setTab] = useState<InspectorTab>('signal')

  const tabs: Array<{ id: InspectorTab; label: string }> = [
    { id: 'input', label: '1. Original Input' },
    { id: 'signal', label: '2. Encoded Signal' },
    { id: 'interpretation', label: '3. Receiver Interpretation' },
    { id: 'output', label: '4. Final Output' },
  ]

  return (
    <section className="sail-panel overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sail-border/80 px-4 pt-3">
        <div className="flex flex-wrap gap-1">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`rounded-t-lg border-b-2 px-3 py-2 text-xs font-medium transition-colors ${
                tab === t.id
                  ? 'border-cyan-400 bg-cyan-500/10 text-cyan-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
        <span className="pb-2 font-mono text-[10px] text-slate-500">
          Monitoring Layer Inspector
        </span>
      </div>

      <div className="p-5 text-xs">
        {!session ? (
          <p className="text-slate-400">
            Run an analysis above to inspect original telemetry, Agent A&apos;s
            learned symbolic sequence, Agent B&apos;s neural predictions, and the
            recommended defensive policy output.
          </p>
        ) : tab === 'input' ? (
          <div className="space-y-3">
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[11px] font-semibold text-slate-300">
                Submitted Description ({session.input_mode.replace(/_/g, ' ')})
              </p>
              <p className="mt-1 text-slate-200">
                {session.incident_text || 'Generated directly from simulated scenario preset.'}
              </p>
            </div>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
              {[
                ['Event ID', session.original_event.event_id],
                ['Device', session.original_event.device_id],
                ['Failed Logins', String(session.original_event.failed_logins)],
                ['Requests / Min', session.original_event.requests_per_minute.toFixed(2)],
                ['Data Transfer', `${session.original_event.data_transfer_mb.toFixed(2)} MB`],
                ['Unusual Access', String(session.original_event.unusual_access)],
                ['Conn. Frequency', session.original_event.connection_frequency.toFixed(2)],
                ['Hour / Duration', `${session.original_event.hour_of_day}h · ${session.original_event.event_duration.toFixed(0)}s`],
              ].map(([k, v]) => (
                <div key={k} className="rounded-lg border border-sail-border/60 bg-sail-panel/60 p-2.5">
                  <p className="text-[10px] text-slate-400">{k}</p>
                  <p className="mt-0.5 font-mono font-semibold text-slate-100">{v}</p>
                </div>
              ))}
            </div>
          </div>
        ) : tab === 'signal' ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/5 p-3">
              <p className="text-[10px] text-slate-400">Symbolic Sequence</p>
              <p className="mt-1 font-mono text-base font-bold text-cyan-300">
                {session.formatted_message}
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Vocabulary / Length</p>
              <p className="mt-1 font-mono text-sm font-semibold text-slate-100">
                V = 16 · L = {session.transmitted_symbols.length} (2.0 Bytes)
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Channel Latency</p>
              <p className="mt-1 font-mono text-sm font-semibold text-slate-100">
                {session.channel_latency_ms.toFixed(4)} ms
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Model Version</p>
              <p className="mt-1 font-mono text-sm font-semibold text-slate-100">
                {session.model_version}
              </p>
            </div>
          </div>
        ) : tab === 'interpretation' ? (
          <div className="space-y-3">
            <p className="text-[11px] text-amber-300/90">
              Note: Outputs below are Agent B&apos;s learned neural predictions from the
              symbolic message alone — kept distinct from verified ground truth.
            </p>
            <div className="grid gap-3 sm:grid-cols-3">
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
                <div
                  key={head.label}
                  className="rounded-lg border border-violet-500/30 bg-violet-500/5 p-3"
                >
                  <p className="text-[10px] text-slate-400">{head.label}</p>
                  <p className="mt-1 font-mono text-sm font-bold text-slate-100">
                    {head.value}
                  </p>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-sail-bg">
                    <div
                      className="h-full rounded-full bg-violet-400"
                      style={{ width: `${Math.round(head.conf * 100)}%` }}
                    />
                  </div>
                  <p className="mt-1 font-mono text-[10px] text-violet-300">
                    Confidence: {(head.conf * 100).toFixed(1)}%
                  </p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
                <p className="text-[10px] text-slate-400">Recommended Defensive Action</p>
                <p className="mt-1 text-sm font-bold text-cyan-300">
                  {session.recommendation.action_display}
                </p>
                <p className="mt-1 text-slate-300">{session.recommendation.rationale}</p>
              </div>
              <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
                <p className="text-[10px] text-slate-400">Human Approval Gateway Status</p>
                <p className="mt-1 font-mono text-sm font-bold text-amber-300">
                  {session.recommendation.approval_status.toUpperCase()} ·{' '}
                  {session.recommendation.execution_status}
                </p>
                <p className="mt-1 text-slate-400">
                  {session.recommendation.requires_approval
                    ? 'Consequential action: strictly requires explicit supervisor approval before modifying simulated host state.'
                    : 'No consequential host change required.'}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
