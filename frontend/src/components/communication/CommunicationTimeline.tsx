import { CheckCircle2, Circle, Loader2 } from 'lucide-react'

const TIMELINE_STEPS = [
  { id: 1, code: '01', label: 'Incident Received' },
  { id: 2, code: '02', label: 'Agent A Processing' },
  { id: 3, code: '03', label: 'Symbolic Signal Generated' },
  { id: 4, code: '04', label: 'Signal Transmitted' },
  { id: 5, code: '05', label: 'Agent B Decoding' },
  { id: 6, code: '06', label: 'Threat Assessment Generated' },
  { id: 7, code: '07', label: 'Recommendation Prepared' },
]

interface CommunicationTimelineProps {
  currentStage: number
  paused: boolean
}

export function CommunicationTimeline({
  currentStage,
  paused,
}: CommunicationTimelineProps) {
  return (
    <section className="sail-panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
          Communication Pipeline Timeline
        </h3>
        <span className="font-mono text-[11px] text-slate-400">
          Step {Math.min(currentStage, 7)} / 7 {paused ? '(Paused)' : ''}
        </span>
      </div>

      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-7">
        {TIMELINE_STEPS.map((step) => {
          const done = currentStage > step.id || (currentStage === 7 && step.id === 7)
          const active = currentStage === step.id && currentStage < 7

          return (
            <div
              key={step.id}
              className={`rounded-lg border px-2.5 py-2 transition-colors ${
                done
                  ? 'border-emerald-500/35 bg-emerald-500/10 text-emerald-200'
                  : active
                    ? 'border-cyan-500/50 bg-cyan-500/15 text-cyan-200 shadow-glow-cyan'
                    : 'border-sail-border/60 bg-sail-bg/60 text-slate-500'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[10px] font-bold">
                  {step.code}
                </span>
                {done ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                ) : active ? (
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
    </section>
  )
}
