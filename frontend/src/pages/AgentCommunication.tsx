import {
  AlertTriangle,
  CheckCircle2,
  History,
  Lock,
  Pause,
  Play,
  RotateCcw,
  SearchCheck,
  ShieldAlert,
  Usb,
  XCircle,
} from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { AgentChannelVisualizer } from '../components/communication/AgentChannelVisualizer'
import { CommunicationTimeline } from '../components/communication/CommunicationTimeline'
import { CustomTestingTabs } from '../components/communication/CustomTestingTabs'
import { TherosUsbPanel } from '../components/communication/TherosUsbPanel'
import {
  analyzeIncident,
  fetchUsbStatus,
  quarantineUsbThreats,
  submitApprovalDecision,
  type AnalyzeResponse,
  type CustomTelemetryInput,
  type UsbStatusResponse,
} from '../services/api'
import { playAgentBeep } from '../utils/sound'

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

  // Theros USB Sentinel live polling state
  const [usbStatus, setUsbStatus] = useState<UsbStatusResponse | null>(null)
  const [usbBusy, setUsbBusy] = useState(false)
  const [usbResolutionMsg, setUsbResolutionMsg] = useState<string | null>(null)
  const lastUsbFingerprintRef = useRef<string>('')
  const autoResolveTimerRef = useRef<number | null>(null)
  const usbPanelRef = useRef<HTMLDivElement | null>(null)

  // Step-by-step progression timer (stages 1 -> 7) when a real session is active
  useEffect(() => {
    if (!session || paused || stage === 0 || stage >= 7) return
    const delayMs = stage === 4 ? 2850 : 650
    const id = window.setTimeout(() => {
      setStage((s) => Math.min(7, s + 1))
    }, delayMs)
    return () => window.clearTimeout(id)
  }, [session, paused, stage])

  const startSessionVisualization = useCallback((res: AnalyzeResponse) => {
    setSession(res)
    setHistory((prev) => [res, ...prev.filter((h) => h.message_id !== res.message_id)].slice(0, 12))
    setDecisionFeedback(null)
    setConfirmApproveOpen(false)
    setPaused(false)
    setStage(1)
  }, [])

  const handleResolveUsb = useCallback(async (drive?: string) => {
    if (autoResolveTimerRef.current !== null) {
      window.clearTimeout(autoResolveTimerRef.current)
      autoResolveTimerRef.current = null
    }
    setUsbBusy(true)
    setErrorMsg(null)
    try {
      const res = await quarantineUsbThreats(drive)
      playAgentBeep('resolved', true)
      const names = res.quarantined_files
        .map((q) => `${q.attack_name} (${q.original_path})`)
        .join(', ')
      setUsbResolutionMsg(
        `Theros automatically resolved & quarantined ${res.quarantined_count} USB threat(s): ${names || 'cleaned'} → moved to Quarantine Vault!`,
      )
      lastUsbFingerprintRef.current = ''
      const updated = await fetchUsbStatus()
      setUsbStatus(updated)
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Theros USB quarantine failed')
    } finally {
      setUsbBusy(false)
    }
  }, [])

  const pollUsbStatus = useCallback(async () => {
    try {
      const status = await fetchUsbStatus()
      setUsbStatus(status)
      if (status.alarm_active && status.findings.length > 0) {
        const fp = status.findings.map((f) => f.file_path).sort().join('|')
        if (fp !== lastUsbFingerprintRef.current) {
          lastUsbFingerprintRef.current = fp
          setUsbResolutionMsg(null)
          const first = status.findings[0]
          try {
            const res = await analyzeIncident({
              incident_text: `USB ${first.drive} ${first.attack_name} detected (${first.file_name})`,
              custom_event: first.telemetry_profile,
            })
            startSessionVisualization(res)
          } catch {
            // keep USB alarm active even if neural pipeline call fails
          }
          // Auto-resolve by Theros after 10s so the user sees the Red Alarm,
          // vibrate, siren beep & 3-agent discussion, then Theros cleans automatically.
          if (autoResolveTimerRef.current !== null) {
            window.clearTimeout(autoResolveTimerRef.current)
          }
          autoResolveTimerRef.current = window.setTimeout(() => {
            autoResolveTimerRef.current = null
            void handleResolveUsb(first.drive)
          }, 10000)
        }
      } else {
        lastUsbFingerprintRef.current = ''
      }
    } catch {
      // Backend offline — ignore silently
    }
  }, [startSessionVisualization, handleResolveUsb])

  useEffect(() => {
    void pollUsbStatus()
    const id = window.setInterval(() => void pollUsbStatus(), 3000)
    return () => {
      window.clearInterval(id)
      if (autoResolveTimerRef.current !== null) {
        window.clearTimeout(autoResolveTimerRef.current)
      }
    }
  }, [pollUsbStatus])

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

  const handleAnalyzeCustomTelemetry = async (telemetry: CustomTelemetryInput) => {
    setSubmitting(true)
    setErrorMsg(null)
    setDecisionFeedback(null)
    try {
      const res = await analyzeIncident({
        incident_text: `Custom telemetry test on ${telemetry.device_id} (logins=${telemetry.failed_logins}, req/m=${telemetry.requests_per_minute}, data=${telemetry.data_transfer_mb}MB)`,
        custom_event: telemetry,
      })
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
      if (decision === 'review') {
        const nextPass = (session.review_pass ?? 0) + 1
        startSessionVisualization({
          ...session,
          message_id: `${session.message_id.split('-R')[0]}-R${nextPass}`,
          review_pass: nextPass,
          precautions: [
            {
              text: `Throttle inbound/outbound traffic on ${session.decoded_prediction.predicted_device} (${session.original_event.requests_per_minute.toFixed(0)} req/min) using strict rate limits.`,
              learned: false,
              times_confirmed: 0,
            },
            {
              text: `Capture packet headers on ${session.decoded_prediction.predicted_device} to isolate flood sources.`,
              learned: false,
              times_confirmed: 0,
            },
            {
              text: `Keep ${session.decoded_prediction.predicted_device} isolated in simulation until request rate normalizes.`,
              learned: false,
              times_confirmed: 0,
            },
          ],
          recommendation: {
            ...session.recommendation,
            approval_status: 'pending',
            execution_status: 'not_executed',
          },
        })
        setDecisionFeedback(`Re-review pass #${nextPass} completed with refined precautions.`)
        return
      }
      setSession({
        ...session,
        recommendation: {
          ...session.recommendation,
          approval_status: decision === 'approve' ? 'approved' : 'rejected',
          execution_status:
            decision === 'approve' ? 'executed_simulated' : 'blocked_rejected',
        },
      })
      setConfirmApproveOpen(false)
      setDecisionFeedback(
        decision === 'approve' ? 'Approved (offline sample).' : 'Rejected (offline sample).',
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
      if (decision === 'review') {
        const nextPass = (session.review_pass ?? 0) + 1
        const refined = await analyzeIncident({
          incident_text: session.incident_text || incidentText,
          device_id: session.original_event.device_id,
          review_pass: nextPass,
          ...(session.input_mode === 'custom_telemetry'
            ? {
                custom_event: {
                  device_id: session.original_event.device_id,
                  failed_logins: session.original_event.failed_logins,
                  requests_per_minute: session.original_event.requests_per_minute,
                  data_transfer_mb: session.original_event.data_transfer_mb,
                  unusual_access: session.original_event.unusual_access,
                  connection_frequency: session.original_event.connection_frequency,
                  hour_of_day: session.original_event.hour_of_day,
                  event_duration: session.original_event.event_duration,
                },
              }
            : {}),
        })
        startSessionVisualization(refined)
        setDecisionFeedback(
          `Re-review pass #${nextPass} complete — refined analysis & host-specific precautions ready.`,
        )
        return
      }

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
          `Approved — ${res.simulation_outcome.device_id} updated (${res.simulation_outcome.new_status}).`,
        )
      } else {
        setDecisionFeedback('Rejected — action blocked.')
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
      {/* Compact Session Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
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
            {session ? session.message_id : 'No active session'}
          </span>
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
            onClick={() => {
              void pollUsbStatus()
              usbPanelRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
              usbStatus?.alarm_active
                ? 'border-red-500 bg-red-600 text-white animate-pulse hover:bg-red-500'
                : usbStatus?.usb_connected
                  ? 'border-emerald-500/45 bg-emerald-500/15 text-emerald-300 hover:bg-emerald-500/25'
                  : 'border-cyan-500/40 bg-cyan-500/10 text-cyan-200 hover:bg-cyan-500/20'
            }`}
          >
            <Usb className="h-3.5 w-3.5" />
            {usbStatus?.alarm_active
              ? `USB Alarm (${usbStatus.findings.length})`
              : 'Scan USB'}
          </button>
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
      </div>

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

      {/* TOP: Communication Pipeline (turns green step-by-step + hover to inspect) */}
      <CommunicationTimeline
        currentStage={stage}
        paused={paused}
        session={session}
      />

      {/* User Input Panel (Free-Text / Custom Telemetry / Manual Symbol Decoder) */}
      <CustomTestingTabs
        incidentText={incidentText}
        onIncidentTextChange={setIncidentText}
        exampleScenarios={EXAMPLE_SCENARIOS}
        submitting={submitting}
        onAnalyzeText={() => void handleAnalyze()}
        onAnalyzeCustomTelemetry={(tel) => void handleAnalyzeCustomTelemetry(tel)}
        onReplaySample={() => startSessionVisualization(RECORDED_TEST_SAMPLE)}
      />

      {errorMsg && (
        <div className="flex items-start gap-2 rounded-xl border border-red-500/40 bg-red-500/10 p-3.5 text-xs text-red-200">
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

      {/* Central Animated Three-Agent Visualizer (Oona <-> Dos <-> Theros) */}
      <AgentChannelVisualizer
        session={session}
        stage={stage}
        paused={paused}
        usbAlarm={Boolean(usbStatus?.alarm_active)}
        usbThreatCount={usbStatus?.findings.length ?? 0}
      />

      {/* Theros USB Sentinel Live Detection, Attack Details & Quarantine Resolution */}
      <div ref={usbPanelRef}>
        <TherosUsbPanel
          usbStatus={usbStatus}
          busy={usbBusy}
          resolutionMsg={usbResolutionMsg}
          onRefresh={() => void pollUsbStatus()}
        />
      </div>

      {/* G. Final Result & Independent Human Approval Panel */}
      {session && stage >= 7 && (
        <section className="sail-panel border-cyan-500/30 p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-cyan-400" />
              <h3 className="text-base font-bold text-slate-100">
                Human Approval
              </h3>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-sail-border bg-sail-bg/90 px-3 py-1 font-mono text-[10px] text-slate-300">
                <Lock className="h-3 w-3 text-amber-400" />
                ISOLATED SYMBOLIC CHANNEL · 16 BITS (2.0 B)
              </span>
              <span className="rounded-full border border-amber-500/40 bg-amber-500/10 px-3 py-1 font-mono text-[11px] font-semibold uppercase text-amber-300">
                {session.recommendation.approval_status} ·{' '}
                {session.recommendation.execution_status}
              </span>
            </div>
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Threat &amp; Risk</p>
              <p className="mt-1 font-semibold capitalize text-slate-100">
                {session.decoded_prediction.predicted_threat.replace(/_/g, ' ')} ·{' '}
                <span className="uppercase text-amber-300">
                  {session.decoded_prediction.predicted_risk}
                </span>
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Device</p>
              <p className="mt-1 font-mono font-bold text-cyan-300">
                {session.recommendation.target_device}
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Signal</p>
              <p className="mt-1 font-mono font-semibold text-violet-300">
                {session.formatted_message} ·{' '}
                {(session.decoded_prediction.overall_confidence * 100).toFixed(1)}%
              </p>
            </div>
            <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <p className="text-[10px] text-slate-400">Action</p>
              <p className="mt-1 font-semibold text-emerald-300">
                {session.recommendation.action_display}
              </p>
            </div>
          </div>

          {decisionFeedback && (
            <div className="mt-3 rounded-lg border border-emerald-500/35 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-200">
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
                Approve
              </button>
              <button
                type="button"
                disabled={decisionBusy}
                onClick={() => void handleDecision('reject')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-red-500/40 bg-red-500/15 px-4 py-2 text-xs font-semibold text-red-300 hover:bg-red-500/25 disabled:opacity-50"
              >
                <XCircle className="h-4 w-4" />
                Reject
              </button>
              <button
                type="button"
                disabled={decisionBusy}
                onClick={() => void handleDecision('review')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2 text-xs font-semibold text-amber-300 hover:bg-amber-500/20 disabled:opacity-50"
              >
                <SearchCheck className="h-4 w-4" />
                Request Review
              </button>
            </div>
          )}
        </section>
      )}

      {/* Confirmation Dialog for Consequential Simulated Actions */}
      {confirmApproveOpen && session && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="sail-panel max-w-sm w-full p-5 border-emerald-500/40">
            <h3 className="text-sm font-bold text-slate-100">
              Confirm Action
            </h3>
            <p className="mt-2 text-xs text-slate-300">
              Approve{' '}
              <strong className="text-cyan-300">
                {session.recommendation.action_display}
              </strong>{' '}
              on{' '}
              <strong className="font-mono text-amber-300">
                {session.recommendation.target_device}
              </strong>
              ? (Simulated only)
            </p>
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmApproveOpen(false)}
                className="rounded-lg border border-sail-border px-3 py-1.5 text-xs text-slate-300 hover:bg-sail-panel"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={decisionBusy}
                onClick={() => void handleDecision('approve')}
                className="rounded-lg bg-emerald-500 px-4 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
              >
                {decisionBusy ? 'Running...' : 'Confirm'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
