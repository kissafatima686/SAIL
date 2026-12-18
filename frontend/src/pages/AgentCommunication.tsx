import {
  AlertTriangle,
  CheckCircle2,
  History,
  Pause,
  Play,
  RotateCcw,
  SearchCheck,
  Send,
  ShieldAlert,
  Trash2,
  XCircle,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { AgentChannelVisualizer } from '../components/communication/AgentChannelVisualizer'
import { CommunicationInspector } from '../components/communication/CommunicationInspector'
import { CommunicationTimeline } from '../components/communication/CommunicationTimeline'
import {
  analyzeIncident,
  submitApprovalDecision,
  type AnalyzeResponse,
} from '../services/api'

const EXAMPLE_SCENARIOS = [
  {
    label: 'Failed Logins (SRV-01)',
    text: 'Critical repeated failed login attempts detected on internal server SRV-01 during off-hours.',
  },
  {
    label: 'Large Data Transfer (PC-02)',
    text: 'Employee computer PC-02 is sending an unusually large high-risk data transfer.',
  },
  {
    label: 'Traffic Spike (PC-04)',
    text: 'High-risk unusual traffic flood detected on PC-04 with spiking requests per minute.',
  },
  {
    label: 'Unusual Resource Access (PC-03)',
    text: 'Device PC-03 is accessing unusual restricted finance resources late at night.',
  },
]

/**
 * Actual recorded output from our trained SAIL checkpoints on held-out test.csv
 * (EVT-004165). Used ONLY if the user clicks "Load Recorded Test Sample" while
 * the live Python API is unreachable — clearly labeled as offline sample.
 */
const RECORDED_TEST_SAMPLE: AnalyzeResponse = {
  input_mode: 'recorded_sample',
  incident_text:
    '[Recorded Held-Out Test Sample EVT-004165] High-volume unusual traffic spike on internal server SRV-01.',
  message_id: 'MSG-REC-4165',
  event_id: 'EVT-004165',
  timestamp: new Date().toISOString(),
  model_version: 'sail-comm-v1.0',
  original_event: {
    event_id: 'EVT-004165',
    device_id: 'SRV-01',
    failed_logins: 1,
    requests_per_minute: 1124.5,
    data_transfer_mb: 215.4,
    unusual_access: 0,
    connection_frequency: 108.2,
    hour_of_day: 2,
    event_duration: 345.0,
    label: 1,
    threat_type: 'unusual_traffic',
    risk_level: 'critical',
  },
  anomaly_result: { anomaly_score: 0.142, prediction: 1, is_anomaly: true },
  classifier_result: {
    threat_type: 'unusual_traffic',
    threat_confidence: 0.99,
    risk_level: 'critical',
  },
  transmitted_symbols: [9, 6, 7, 5],
  received_symbols: [9, 6, 7, 5],
  formatted_message: '[9, 6, 7, 5]',
  channel_latency_ms: 0.0285,
  decoded_prediction: {
    predicted_threat: 'unusual_traffic',
    threat_confidence: 0.98,
    predicted_risk: 'critical',
    risk_confidence: 0.89,
    predicted_device: 'SRV-01',
    device_confidence: 0.96,
    overall_confidence: 0.9433,
  },
  recommendation: {
    action_id: 'ACT-OFFLINE-DEMO',
    recommended_action: 'isolate_device',
    action_display: 'Temporarily isolate simulated device',
    target_device: 'SRV-01',
    requires_approval: true,
    rationale:
      'Critical-risk unusual_traffic predicted on SRV-01; recommending temporary simulated isolation.',
    approval_status: 'pending',
    execution_status: 'not_executed',
  },
}

export function AgentCommunication() {
  const [incidentText, setIncidentText] = useState(EXAMPLE_SCENARIOS[2].text)
  const [session, setSession] = useState<AnalyzeResponse | null>(null)
  const [history, setHistory] = useState<AnalyzeResponse[]>([])
  const [showHistory, setShowHistory] = useState(false)
  const [stage, setStage] = useState(0)
  const [paused, setPaused] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [decisionBusy, setDecisionBusy] = useState(false)
  const [decisionFeedback, setDecisionFeedback] = useState<string | null>(null)
  const [confirmApproveOpen, setConfirmApproveOpen] = useState(false)

  // Step-by-step progression timer (stages 1 -> 7) when a real session is active
  useEffect(() => {
    if (!session || paused || stage === 0 || stage >= 7) return
    const delayMs = stage === 4 ? 1150 : 650
    const id = window.setTimeout(() => {
      setStage((s) => Math.min(7, s + 1))
    }, delayMs)
    return () => window.clearTimeout(id)
  }, [session, paused, stage])

  const startSessionVisualization = (res: AnalyzeResponse) => {
    setSession(res)
    setHistory((prev) => [res, ...prev.filter((h) => h.message_id !== res.message_id)].slice(0, 12))
    setDecisionFeedback(null)
    setConfirmApproveOpen(false)
    setPaused(false)
    setStage(1)
  }

  const handleAnalyze = async () => {
    setSubmitting(true)
    setErrorMsg(null)
    setDecisionFeedback(null)
    try {
      const res = await analyzeIncident({ incident_text: incidentText })
      startSessionVisualization(res)
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to reach SAIL backend API'
      setErrorMsg(msg)
    } finally {
      setSubmitting(false)
    }
  }

  const handleReset = () => {
    setSession(null)
    setStage(0)
    setPaused(false)
    setErrorMsg(null)
    setDecisionFeedback(null)
    setConfirmApproveOpen(false)
  }

  const handleDecision = async (decision: 'approve' | 'reject' | 'review') => {
    if (!session) return
    if (session.input_mode === 'recorded_sample') {
      setSession({
        ...session,
        recommendation: {
          ...session.recommendation,
          approval_status:
            decision === 'approve'
              ? 'approved'
              : decision === 'reject'
                ? 'rejected'
                : 'review_requested',
          execution_status:
            decision === 'approve'
              ? 'executed_simulated'
              : decision === 'reject'
                ? 'blocked_rejected'
                : 'not_executed',
        },
      })
      setConfirmApproveOpen(false)
      setDecisionFeedback(
        `[Offline Recorded Sample] Marked as ${decision.toUpperCase()}. Start python -m api.server to persist decisions to logs/audit_log.jsonl.`,
      )
      return
    }

    setDecisionBusy(true)
    setErrorMsg(null)
    try {
      const res = await submitApprovalDecision(
        session.recommendation.action_id,
        decision,
        `Supervisor ${decision} via SAIL Web SOC Lab`,
      )
      setSession({
        ...session,
        recommendation: {
          ...session.recommendation,
          approval_status: res.request.approval_status,
          execution_status: res.request.execution_status,
        },
      })
      setConfirmApproveOpen(false)
      if (res.simulation_outcome) {
        setDecisionFeedback(
          `APPROVED & EXECUTED (SIMULATED): ${res.simulation_outcome.device_id} transitioned ${res.simulation_outcome.previous_status} → ${res.simulation_outcome.new_status}. Logged to audit_log.jsonl.`,
        )
      } else if (decision === 'reject') {
        setDecisionFeedback(
          `REJECTED: Action ${session.recommendation.action_id} permanently blocked and logged.`,
        )
      } else {
        setDecisionFeedback(
          `FURTHER REVIEW REQUESTED: Action ${session.recommendation.action_id} remains unexecuted.`,
        )
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Decision submission failed')
    } finally {
      setDecisionBusy(false)
    }
  }

  const canDecide =
    session !== null &&
    stage >= 7 &&
    session.recommendation.requires_approval &&
    (session.recommendation.approval_status === 'pending' ||
      session.recommendation.approval_status === 'review_requested')

  return (
    <div className="space-y-6">
      {/* A. Page Header & Session Controls */}
      <section className="sail-panel flex flex-wrap items-center justify-between gap-4 p-5">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-cyan-300">
              {stage === 0
                ? 'IDLE'
                : paused
                  ? 'PAUSED'
                  : stage < 7
                    ? `STAGE ${stage}/7 ACTIVE`
                    : 'COMPLETED'}
            </span>
            <span className="font-mono text-xs text-slate-400">
              Session: {session ? session.message_id : 'No active session'}
            </span>
          </div>
          <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-100">
            Agent Communication Lab
          </h2>
          <p className="text-xs text-slate-400">
            Observe how autonomous agents exchange learned symbolic signals and
            coordinate threat analysis.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {stage > 0 && stage < 7 && (
            <button
              type="button"
              onClick={() => setPaused((p) => !p)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-cyan-500/40"
            >
              {paused ? <Play className="h-3.5 w-3.5 text-cyan-400" /> : <Pause className="h-3.5 w-3.5 text-amber-400" />}
              {paused ? 'Resume' : 'Pause'}
            </button>
          )}
          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-slate-500"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset Session
          </button>
          <button
            type="button"
            onClick={() => setShowHistory((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-violet-500/40"
          >
            <History className="h-3.5 w-3.5 text-violet-400" />
            Previous Sessions ({history.length})
          </button>
        </div>
      </section>

      {/* Previous Sessions Drawer (when toggled) */}
      {showHistory && (
        <section className="sail-panel p-4">
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
            Recent Lab Sessions
          </h3>
          {history.length === 0 ? (
            <p className="text-xs text-slate-400">
              No sessions run yet in this browser tab.
            </p>
          ) : (
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {history.map((h) => (
                <button
                  key={h.message_id}
                  type="button"
                  onClick={() => {
                    setSession(h)
                    setStage(7)
                    setPaused(false)
                    setShowHistory(false)
                  }}
                  className="sail-card p-3 text-left text-xs hover:border-cyan-500/40"
                >
                  <div className="flex items-center justify-between font-mono text-[11px]">
                    <span className="text-cyan-300">{h.event_id}</span>
                    <span className="text-violet-300">{h.formatted_message}</span>
                  </div>
                  <p className="mt-1 truncate text-slate-200">
                    {h.decoded_prediction.predicted_threat.replace(/_/g, ' ')} ·{' '}
                    {h.decoded_prediction.predicted_device}
                  </p>
                </button>
              ))}
            </div>
          )}
        </section>
      )}

      {/* B. User Input Panel */}
      <section className="sail-panel p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-slate-100">
              Describe a Security Incident
            </h3>
            <p className="text-[11px] text-slate-400">
              Transparently mapped to simulated numerical telemetry, then processed by
              Isolation Forest, Random Forest, and trained PyTorch Agents A &amp; B.
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {EXAMPLE_SCENARIOS.map((ex) => (
              <button
                key={ex.label}
                type="button"
                onClick={() => setIncidentText(ex.text)}
                className="rounded-md border border-sail-border bg-sail-bg/80 px-2.5 py-1 text-[11px] text-slate-300 transition-colors hover:border-cyan-500/50 hover:text-cyan-200"
              >
                {ex.label}
              </button>
            ))}
          </div>
        </div>

        <textarea
          rows={3}
          value={incidentText}
          onChange={(e) => setIncidentText(e.target.value)}
          placeholder="Describe the suspicious activity you want SAIL to investigate..."
          className="mt-3 w-full rounded-xl border border-sail-border bg-sail-bg/90 p-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-cyan-500/60 focus:outline-none focus:ring-1 focus:ring-cyan-500/40"
        />

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={() => setIncidentText('')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border px-3 py-1.5 text-xs text-slate-400 hover:border-slate-600 hover:text-slate-200"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Clear
          </button>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => startSessionVisualization(RECORDED_TEST_SAMPLE)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-violet-500/35 bg-violet-500/10 px-3 py-2 text-xs font-medium text-violet-300 hover:bg-violet-500/20"
            >
              Replay Recorded Test Sample
            </button>
            <button
              type="button"
              disabled={submitting || !incidentText.trim()}
              onClick={() => void handleAnalyze()}
              className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 shadow-glow-cyan transition-colors hover:bg-cyan-400 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              {submitting ? 'Running Neural Agents...' : 'Analyze Incident'}
            </button>
          </div>
        </div>

        {errorMsg && (
          <div className="mt-3 flex items-start gap-2 rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
            <div>
              <p className="font-semibold">Backend Analysis Error</p>
              <p className="mt-0.5 text-red-300/90">{errorMsg}</p>
              <p className="mt-1 text-[11px] text-slate-300">
                Make sure <code className="font-mono">python -m api.server</code> is
                running, or click <strong>Replay Recorded Test Sample</strong> to
                preview our recorded held-out test exchange (`EVT-004165`).
              </p>
            </div>
          </div>
        )}
      </section>

      {/* C & D. Central Animated Two-Agent Communication Visualizer */}
      <AgentChannelVisualizer session={session} stage={stage} paused={paused} />

      {/* E. 7-Step Communication Timeline */}
      <CommunicationTimeline currentStage={stage} paused={paused} />

      {/* F. 4-Tab Agent Communication Inspector */}
      <CommunicationInspector session={session} />

      {/* G. Final Result & Independent Human Approval Panel */}
      {session && stage >= 7 && (
        <section className="sail-panel border-cyan-500/30 p-5">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-5 w-5 text-cyan-400" />
                <h3 className="text-base font-bold text-slate-100">
                  Final Assessment &amp; Human Approval Gateway
                </h3>
              </div>
              <p className="text-xs text-slate-400">
                Agent B recommends actions only. Consequential simulated actions
                require explicit human supervisor approval.
              </p>
            </div>

            <span className="rounded-full border border-amber-500/40 bg-amber-500/10 px-3 py-1 font-mono text-xs font-semibold uppercase text-amber-300">
              {session.recommendation.approval_status} ·{' '}
              {session.recommendation.execution_status}
            </span>
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Predicted Threat &amp; Risk</p>
              <p className="mt-1 font-semibold text-slate-100">
                {session.decoded_prediction.predicted_threat.replace(/_/g, ' ')} ·{' '}
                <span className="uppercase text-amber-300">
                  {session.decoded_prediction.predicted_risk}
                </span>
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Affected Simulated Device</p>
              <p className="mt-1 font-mono font-bold text-cyan-300">
                {session.recommendation.target_device}
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Agent A Signal / Confidence</p>
              <p className="mt-1 font-mono font-semibold text-violet-300">
                {session.formatted_message} ·{' '}
                {(session.decoded_prediction.overall_confidence * 100).toFixed(1)}%
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Recommended Solution</p>
              <p className="mt-1 font-semibold text-emerald-300">
                {session.recommendation.action_display}
              </p>
            </div>
          </div>

          <p className="mt-3 text-xs text-slate-300">
            <strong>Rationale:</strong> {session.recommendation.rationale}
          </p>

          {decisionFeedback && (
            <div className="mt-3 rounded-lg border border-emerald-500/35 bg-emerald-500/10 p-3 text-xs text-emerald-200">
              {decisionFeedback}
            </div>
          )}

          {canDecide && (
            <div className="mt-4 flex flex-wrap items-center gap-2.5 border-t border-sail-border/70 pt-4">
              <button
                type="button"
                disabled={decisionBusy}
                onClick={() => setConfirmApproveOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
              >
                <CheckCircle2 className="h-4 w-4" />
                Approve Simulated Action
              </button>
              <button
                type="button"
                disabled={decisionBusy}
                onClick={() => void handleDecision('reject')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-red-500/40 bg-red-500/15 px-4 py-2 text-xs font-semibold text-red-300 hover:bg-red-500/25 disabled:opacity-50"
              >
                <XCircle className="h-4 w-4" />
                Reject Action
              </button>
              <button
                type="button"
                disabled={decisionBusy}
                onClick={() => void handleDecision('review')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2 text-xs font-semibold text-amber-300 hover:bg-amber-500/20 disabled:opacity-50"
              >
                <SearchCheck className="h-4 w-4" />
                Request Further Analysis
              </button>
            </div>
          )}
        </section>
      )}

      {/* Confirmation Dialog for Consequential Simulated Actions */}
      {confirmApproveOpen && session && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="sail-panel max-w-md w-full p-6 border-emerald-500/40">
            <h3 className="text-base font-bold text-slate-100">
              Confirm Simulated Defensive Action
            </h3>
            <p className="mt-2 text-xs text-slate-300">
              You are about to approve{' '}
              <strong className="text-cyan-300">
                {session.recommendation.action_display}
              </strong>{' '}
              on simulated host{' '}
              <strong className="font-mono text-amber-300">
                {session.recommendation.target_device}
              </strong>
              . This updates only the local virtual simulator and writes an
              immutable record to <code className="font-mono">audit_log.jsonl</code>.
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmApproveOpen(false)}
                className="rounded-lg border border-sail-border px-3.5 py-1.5 text-xs text-slate-300 hover:bg-sail-panel"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={decisionBusy}
                onClick={() => void handleDecision('approve')}
                className="rounded-lg bg-emerald-500 px-4 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
              >
                {decisionBusy ? 'Executing...' : 'Confirm & Execute (Simulated)'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
