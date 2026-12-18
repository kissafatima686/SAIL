import { Cpu, Radio, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'

interface AgentStatusCardsProps {
  backendLive: boolean
  agentAReady: boolean
  agentBReady: boolean
  eventsProcessed: number
  messagesReceived: number
  latestThreat: string
  latestSignal: string
  latestInterpretation: string
  latestRecommendation: string
  modelVersion: string
}

export function AgentStatusCards({
  backendLive,
  agentAReady,
  agentBReady,
  eventsProcessed,
  messagesReceived,
  latestThreat,
  latestSignal,
  latestInterpretation,
  latestRecommendation,
  modelVersion,
}: AgentStatusCardsProps) {
  return (
    <section
      aria-label="Multi-Agent System Status"
      className="grid gap-4 lg:grid-cols-2"
    >
      {/* Agent A — Threat Detector / Sender (Cyan Identity) */}
      <div className="sail-panel relative overflow-hidden p-5 border-cyan-500/30">
        <div className="pointer-events-none absolute -right-12 -top-12 h-36 w-36 rounded-full bg-cyan-500/10 blur-2xl" />

        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="relative flex h-11 w-11 items-center justify-center rounded-xl border border-cyan-500/40 bg-cyan-500/15 shadow-glow-cyan">
              <Cpu className="h-5 w-5 text-cyan-400" />
              <span
                className={`absolute -right-1 -top-1 h-3 w-3 rounded-full ring-2 ring-sail-surface ${
                  agentAReady ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'
                }`}
              />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-bold text-slate-100">
                  Agent A — Threat Detector
                </h3>
                <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-cyan-300 border border-cyan-500/30">
                  SENDER
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Encodes telemetry + detector signals into 4 discrete symbols (V=16)
              </p>
            </div>
          </div>

          <span
            className={`shrink-0 rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
              agentAReady
                ? 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300'
                : 'border-amber-500/35 bg-amber-500/10 text-amber-300'
            }`}
          >
            {agentAReady ? 'READY' : backendLive ? 'NOT LOADED' : 'PREVIEW'}
          </span>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
          <div className="rounded-lg border border-sail-border/70 bg-sail-bg/60 p-3">
            <p className="text-[11px] text-slate-400">Model Checkpoint</p>
            <p className="mt-0.5 font-mono text-slate-200">
              sender.pt · {modelVersion}
            </p>
          </div>
          <div className="rounded-lg border border-sail-border/70 bg-sail-bg/60 p-3">
            <p className="text-[11px] text-slate-400">Events Processed</p>
            <p className="mt-0.5 font-mono font-semibold text-cyan-300">
              {eventsProcessed.toLocaleString()}
            </p>
          </div>
          <div className="rounded-lg border border-sail-border/70 bg-sail-bg/60 p-3">
            <p className="text-[11px] text-slate-400">Latest Detected Threat</p>
            <p className="mt-0.5 truncate font-medium text-slate-100">
              {latestThreat}
            </p>
          </div>
          <div className="rounded-lg border border-sail-border/70 bg-sail-bg/60 p-3">
            <p className="text-[11px] text-slate-400">Last Symbolic Signal</p>
            <p className="mt-0.5 font-mono font-semibold text-cyan-300">
              {latestSignal}
            </p>
          </div>
        </div>
      </div>

      {/* Agent B — Defense Analyst / Receiver (Violet Identity) */}
      <div className="sail-panel relative overflow-hidden p-5 border-violet-500/30">
        <div className="pointer-events-none absolute -right-12 -top-12 h-36 w-36 rounded-full bg-violet-500/10 blur-2xl" />

        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="relative flex h-11 w-11 items-center justify-center rounded-xl border border-violet-500/40 bg-violet-500/15 shadow-glow-violet">
              <ShieldCheck className="h-5 w-5 text-violet-400" />
              <span
                className={`absolute -right-1 -top-1 h-3 w-3 rounded-full ring-2 ring-sail-surface ${
                  agentBReady ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'
                }`}
              />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-bold text-slate-100">
                  Agent B — Defense Analyst
                </h3>
                <span className="rounded bg-violet-500/15 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-violet-300 border border-violet-500/30">
                  RECEIVER
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Symbol-only isolated decoder reconstructing threat, risk & device
              </p>
            </div>
          </div>

          <span
            className={`shrink-0 rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
              agentBReady
                ? 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300'
                : 'border-amber-500/35 bg-amber-500/10 text-amber-300'
            }`}
          >
            {agentBReady ? 'READY' : backendLive ? 'NOT LOADED' : 'PREVIEW'}
          </span>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
          <div className="rounded-lg border border-sail-border/70 bg-sail-bg/60 p-3">
            <p className="text-[11px] text-slate-400">Model Checkpoint</p>
            <p className="mt-0.5 font-mono text-slate-200">
              receiver.pt · Isolated
            </p>
          </div>
          <div className="rounded-lg border border-sail-border/70 bg-sail-bg/60 p-3">
            <p className="text-[11px] text-slate-400">Messages Decoded</p>
            <p className="mt-0.5 font-mono font-semibold text-violet-300">
              {messagesReceived.toLocaleString()}
            </p>
          </div>
          <div className="rounded-lg border border-sail-border/70 bg-sail-bg/60 p-3">
            <p className="text-[11px] text-slate-400">Latest Interpretation</p>
            <p className="mt-0.5 truncate font-medium text-slate-100">
              {latestInterpretation}
            </p>
          </div>
          <div className="rounded-lg border border-sail-border/70 bg-sail-bg/60 p-3">
            <p className="text-[11px] text-slate-400">Latest Recommendation</p>
            <div className="mt-0.5 flex items-center justify-between gap-2">
              <span className="truncate font-medium text-violet-300">
                {latestRecommendation}
              </span>
              <Link
                to="/communication"
                title="Open Agent Communication Lab"
                className="shrink-0 text-cyan-400 hover:text-cyan-300"
              >
                <Radio className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
