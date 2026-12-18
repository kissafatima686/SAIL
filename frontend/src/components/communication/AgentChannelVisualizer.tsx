import { motion, useReducedMotion } from 'framer-motion'
import { Cpu, Lock, Radio, ShieldCheck } from 'lucide-react'
import type { AnalyzeResponse } from '../../services/api'

interface AgentChannelVisualizerProps {
  session: AnalyzeResponse | null
  /** 0 = idle, 1..7 = active timeline stage */
  stage: number
  paused: boolean
}

const RISK_TEXT_COLOR: Record<string, string> = {
  low: 'text-emerald-400',
  medium: 'text-amber-400',
  high: 'text-orange-400',
  critical: 'text-red-400',
}

export function AgentChannelVisualizer({
  session,
  stage,
  paused,
}: AgentChannelVisualizerProps) {
  const reducedMotion = useReducedMotion()

  const agentAActive = stage >= 2 && stage <= 4 && !paused
  const transmitting = stage === 4 && !paused
  const signalVisible = stage >= 3 && session !== null
  const agentBActive = stage >= 5 && stage <= 7 && !paused
  const decodedVisible = stage >= 6 && session !== null

  const symbols = session?.received_symbols ?? [0, 0, 0, 0]

  const agentAStatus =
    stage === 0
      ? 'Standby'
      : stage === 1
        ? 'Receiving Event'
        : stage === 2
          ? 'Extracting Features'
          : stage === 3
            ? 'Generating Symbols'
            : stage === 4
              ? 'Transmitting Signal'
              : 'Signal Dispatched'

  const agentBStatus =
    stage < 4
      ? 'Listening on Channel'
      : stage === 4
        ? 'Receiving Symbols'
        : stage === 5
          ? 'Decoding Neural Signal'
          : stage === 6
            ? 'Assessing Threat'
            : 'Recommendation Ready'

  return (
    <section
      aria-label="Two-Agent Emergent Symbolic Communication"
      className="sail-panel relative overflow-hidden p-5 sm:p-6"
    >
      {/* Subtle dual-accent ambient glow */}
      <div className="pointer-events-none absolute -left-24 top-1/2 h-64 w-64 -translate-y-1/2 rounded-full bg-cyan-500/10 blur-3xl" />
      <div className="pointer-events-none absolute -right-24 top-1/2 h-64 w-64 -translate-y-1/2 rounded-full bg-violet-500/10 blur-3xl" />

      <div className="relative grid gap-6 lg:grid-cols-[1fr_1.15fr_1fr] items-center">
        {/* ==================== LEFT: AGENT A (CYAN) ==================== */}
        <div className="flex flex-col items-center">
          <div className="relative flex h-28 w-28 items-center justify-center">
            {/* Outer animated ring */}
            <motion.div
              className="absolute inset-0 rounded-full border border-cyan-500/40"
              animate={
                agentAActive && !reducedMotion
                  ? { scale: [1, 1.14, 1], opacity: [0.7, 0.2, 0.7] }
                  : { scale: 1, opacity: 0.35 }
              }
              transition={{ duration: 1.8, repeat: Infinity, ease: 'easeInOut' }}
            />
            <motion.div
              className="absolute inset-2.5 rounded-full border border-dashed border-cyan-400/50"
              animate={
                agentAActive && !reducedMotion ? { rotate: 360 } : { rotate: 0 }
              }
              transition={{ duration: 8, repeat: Infinity, ease: 'linear' }}
            />
            <div
              className={`relative flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 bg-sail-bg/95 transition-shadow duration-300 ${
                agentAActive
                  ? 'border-cyan-400 shadow-[0_0_28px_rgba(6,182,212,0.55)]'
                  : 'border-cyan-500/50 shadow-glow-cyan'
              }`}
            >
              <Cpu className="h-7 w-7 text-cyan-400" />
              <span className="mt-0.5 font-mono text-[9px] font-bold tracking-widest text-cyan-300">
                AGENT A
              </span>
              <span
                className={`absolute right-1 top-1 h-3 w-3 rounded-full ring-2 ring-sail-bg ${
                  agentAActive ? 'bg-cyan-400 animate-ping' : 'bg-emerald-400'
                }`}
              />
            </div>
          </div>

          <h3 className="mt-3 text-sm font-bold text-slate-100">
            Threat Detector / Sender
          </h3>
          <span className="mt-1 rounded-full border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-cyan-300">
            {paused ? 'PAUSED' : agentAStatus.toUpperCase()}
          </span>

          {/* Agent A Telemetry Panel */}
          <div className="mt-4 w-full rounded-xl border border-sail-border/80 bg-sail-bg/80 p-3.5 text-xs space-y-2">
            <div className="flex items-center justify-between text-[11px]">
              <span className="text-slate-400">Incoming Event</span>
              <span className="font-mono font-semibold text-cyan-300">
                {session ? `${session.event_id} (${session.original_event.device_id})` : '—'}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-1.5 text-[11px]">
              <div className="rounded bg-sail-panel/80 px-2 py-1">
                <span className="text-slate-400">Logins: </span>
                <span className="font-mono text-slate-100">
                  {session ? session.original_event.failed_logins : '—'}
                </span>
              </div>
              <div className="rounded bg-sail-panel/80 px-2 py-1">
                <span className="text-slate-400">Req/m: </span>
                <span className="font-mono text-slate-100">
                  {session ? session.original_event.requests_per_minute.toFixed(0) : '—'}
                </span>
              </div>
              <div className="rounded bg-sail-panel/80 px-2 py-1">
                <span className="text-slate-400">Data: </span>
                <span className="font-mono text-slate-100">
                  {session ? `${session.original_event.data_transfer_mb.toFixed(0)} MB` : '—'}
                </span>
              </div>
              <div className="rounded bg-sail-panel/80 px-2 py-1">
                <span className="text-slate-400">Anom: </span>
                <span className="font-mono text-slate-100">
                  {session ? session.anomaly_result.anomaly_score.toFixed(3) : '—'}
                </span>
              </div>
            </div>
            <div className="flex items-center justify-between border-t border-sail-border/60 pt-2 text-[11px]">
              <span className="text-slate-400">Upstream RF Assessment</span>
              <span className="font-medium text-slate-100">
                {session && stage >= 2
                  ? session.classifier_result.threat_type.replace(/_/g, ' ')
                  : '—'}
              </span>
            </div>
          </div>
        </div>

        {/* ==================== CENTER: SYMBOLIC CHANNEL ==================== */}
        <div className="flex flex-col items-center justify-center py-2">
          <div className="mb-2 flex items-center gap-1.5 rounded-full border border-sail-border bg-sail-bg/90 px-3 py-1 font-mono text-[10px] text-slate-300">
            <Lock className="h-3 w-3 text-cyan-400" />
            <span>ISOLATED SYMBOLIC CHANNEL · 16 BITS (2.0 B)</span>
          </div>

          {/* Animated SVG Conduit */}
          <div className="relative flex h-24 w-full items-center justify-center">
            <svg
              viewBox="0 0 360 80"
              className="h-20 w-full overflow-visible"
              aria-hidden="true"
            >
              <defs>
                <linearGradient id="sailChannelGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#06b6d4" />
                  <stop offset="50%" stopColor="#38bdf8" />
                  <stop offset="100%" stopColor="#8b5cf6" />
                </linearGradient>
              </defs>

              {/* Base rail */}
              <line
                x1="12"
                y1="40"
                x2="348"
                y2="40"
                stroke="#1e2e4f"
                strokeWidth="3"
                strokeLinecap="round"
              />

              {/* Active glowing conduit */}
              <motion.path
                d="M 12 40 L 348 40"
                fill="none"
                stroke="url(#sailChannelGrad)"
                strokeWidth="3"
                strokeLinecap="round"
                strokeDasharray="10 6"
                initial={{ strokeDashoffset: 32, opacity: 0.25 }}
                animate={{
                  strokeDashoffset: stage >= 4 ? 0 : 16,
                  opacity: stage >= 3 ? 0.95 : 0.3,
                }}
                transition={{ duration: 0.65, ease: 'easeInOut' }}
              />

              {/* Traveling particle dots when transmitting */}
              {transmitting && !reducedMotion && (
                <>
                  {[0, 0.35, 0.7].map((delay) => (
                    <motion.circle
                      key={delay}
                      cy="40"
                      r="4.5"
                      fill="#22d3ee"
                      initial={{ cx: 18, opacity: 0 }}
                      animate={{ cx: [18, 342], opacity: [0, 1, 1, 0] }}
                      transition={{
                        duration: 1.15,
                        delay,
                        repeat: Infinity,
                        ease: 'easeInOut',
                      }}
                    />
                  ))}
                </>
              )}
            </svg>

            {/* Floating Discrete 4-Symbol Packet */}
            <motion.div
              className="absolute flex items-center gap-1.5 rounded-xl border border-cyan-500/45 bg-sail-surface/95 px-3 py-2 shadow-glow-cyan backdrop-blur-md"
              initial={false}
              animate={
                reducedMotion
                  ? { x: 0, opacity: signalVisible ? 1 : 0.4 }
                  : stage === 3
                    ? { x: -46, opacity: 1, scale: 1.03 }
                    : stage === 4
                      ? { x: 0, opacity: 1, scale: 1.06 }
                      : stage >= 5
                        ? { x: 42, opacity: 1, scale: 1 }
                        : { x: 0, opacity: 0.45, scale: 0.95 }
              }
              transition={{ duration: 0.55, ease: 'easeInOut' }}
            >
              <Radio className="h-3.5 w-3.5 text-cyan-400" />
              <div className="flex items-center gap-1 font-mono text-sm font-bold">
                {(signalVisible ? symbols : ['?', '?', '?', '?']).map((sym, idx) => (
                  <span
                    key={idx}
                    className={`flex h-7 min-w-[28px] items-center justify-center rounded-md border px-1.5 ${
                      signalVisible
                        ? 'border-cyan-400/50 bg-cyan-500/15 text-cyan-200'
                        : 'border-sail-border bg-sail-bg text-slate-500'
                    }`}
                  >
                    {sym}
                  </span>
                ))}
              </div>
            </motion.div>
          </div>

          <p className="mt-1 text-center text-[11px] text-slate-400">
            {signalVisible
              ? `Learned signal from trained SenderAgent (${session?.channel_latency_ms.toFixed(3)} ms)`
              : 'Submit an incident to observe learned symbolic transmission'}
          </p>
        </div>

        {/* ==================== RIGHT: AGENT B (VIOLET) ==================== */}
        <div className="flex flex-col items-center">
          <div className="relative flex h-28 w-28 items-center justify-center">
            <motion.div
              className="absolute inset-0 rounded-full border border-violet-500/40"
              animate={
                agentBActive && !reducedMotion
                  ? { scale: [1, 1.14, 1], opacity: [0.7, 0.2, 0.7] }
                  : { scale: 1, opacity: 0.35 }
              }
              transition={{ duration: 1.8, repeat: Infinity, ease: 'easeInOut' }}
            />
            <motion.div
              className="absolute inset-2.5 rounded-full border border-dashed border-violet-400/50"
              animate={
                agentBActive && !reducedMotion ? { rotate: -360 } : { rotate: 0 }
              }
              transition={{ duration: 8, repeat: Infinity, ease: 'linear' }}
            />
            <div
              className={`relative flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 bg-sail-bg/95 transition-shadow duration-300 ${
                agentBActive
                  ? 'border-violet-400 shadow-[0_0_28px_rgba(139,92,246,0.55)]'
                  : 'border-violet-500/50 shadow-glow-violet'
              }`}
            >
              <ShieldCheck className="h-7 w-7 text-violet-400" />
              <span className="mt-0.5 font-mono text-[9px] font-bold tracking-widest text-violet-300">
                AGENT B
              </span>
              <span
                className={`absolute right-1 top-1 h-3 w-3 rounded-full ring-2 ring-sail-bg ${
                  agentBActive ? 'bg-violet-400 animate-ping' : 'bg-emerald-400'
                }`}
              />
            </div>
          </div>

          <h3 className="mt-3 text-sm font-bold text-slate-100">
            Defense Analyst / Receiver
          </h3>
          <span className="mt-1 rounded-full border border-violet-500/35 bg-violet-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-violet-300">
            {paused ? 'PAUSED' : agentBStatus.toUpperCase()}
          </span>

          {/* Agent B Decoded Panel */}
          <div className="mt-4 w-full rounded-xl border border-sail-border/80 bg-sail-bg/80 p-3.5 text-xs space-y-2">
            <div className="flex items-center justify-between text-[11px]">
              <span className="text-slate-400">Received Signal</span>
              <span className="font-mono font-semibold text-violet-300">
                {stage >= 5 && session ? session.formatted_message : '—'}
              </span>
            </div>
            <div className="flex items-center justify-between text-[11px]">
              <span className="text-slate-400">Decoded Threat</span>
              <span className="font-semibold text-slate-100">
                {decodedVisible
                  ? session.decoded_prediction.predicted_threat.replace(/_/g, ' ')
                  : '—'}
              </span>
            </div>
            <div className="flex items-center justify-between text-[11px]">
              <span className="text-slate-400">Predicted Risk / Host</span>
              <span className="font-mono font-semibold">
                {decodedVisible ? (
                  <>
                    <span
                      className={
                        RISK_TEXT_COLOR[session.decoded_prediction.predicted_risk] ??
                        'text-slate-200'
                      }
                    >
                      {session.decoded_prediction.predicted_risk.toUpperCase()}
                    </span>{' '}
                    · <span className="text-slate-200">{session.decoded_prediction.predicted_device}</span>
                  </>
                ) : (
                  '—'
                )}
              </span>
            </div>
            <div className="flex items-center justify-between border-t border-sail-border/60 pt-2 text-[11px]">
              <span className="text-slate-400">Proposed Action</span>
              <span className="truncate font-semibold text-violet-300">
                {stage >= 7 && session
                  ? session.recommendation.action_display
                  : '—'}
              </span>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
