import { ArrowRight, Layers, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'

interface StagePlaceholderProps {
  title: string
  subtitle: string
  stageNumber: number
  plannedFeatures: string[]
}

export function StagePlaceholder({
  title,
  subtitle,
  stageNumber,
  plannedFeatures,
}: StagePlaceholderProps) {
  return (
    <div className="space-y-6">
      <div className="sail-panel p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-2 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 font-mono text-xs text-cyan-300">
              <Layers className="h-3.5 w-3.5" />
              Stage 1 Shell · Scheduled for Stage {stageNumber}
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-100">
              {title}
            </h2>
            <p className="max-w-2xl text-sm text-slate-400">{subtitle}</p>
          </div>

          <div className="flex items-center gap-2 rounded-lg border border-sail-border bg-sail-panel/80 px-3 py-2 text-xs text-slate-300">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            <span>Simulated Environment Only</span>
          </div>
        </div>

        <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {plannedFeatures.map((feat) => (
            <div
              key={feat}
              className="sail-card flex items-start gap-2.5 p-4 text-xs text-slate-300"
            >
              <ArrowRight className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan-400" />
              <span>{feat}</span>
            </div>
          ))}
        </div>

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-sail-border/70 pt-4 text-xs text-slate-400">
          <span>
            No fabricated live metrics are shown here. Real components will be
            implemented incrementally in Stage {stageNumber}.
          </span>
          <Link
            to="/communication"
            className="inline-flex items-center gap-1.5 font-medium text-cyan-400 hover:text-cyan-300"
          >
            Preview Agent Communication Route
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>
    </div>
  )
}
