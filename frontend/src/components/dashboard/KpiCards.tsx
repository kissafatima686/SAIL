import {
  Activity,
  CheckCircle2,
  Clock,
  Radio,
  SearchCheck,
  ShieldAlert,
  type LucideIcon,
} from 'lucide-react'

export interface KpiCardItem {
  id: string
  label: string
  value: string
  sublabel: string
  badge?: string
  accent: 'cyan' | 'violet' | 'emerald' | 'amber' | 'crimson' | 'slate'
  icon: LucideIcon
}

interface KpiCardsProps {
  items: KpiCardItem[]
}

const ACCENT_STYLES: Record<
  KpiCardItem['accent'],
  { iconBox: string; badge: string; hover: string }
> = {
  cyan: {
    iconBox: 'bg-cyan-500/12 text-cyan-400 border-cyan-500/30',
    badge: 'text-cyan-300 bg-cyan-500/10 border-cyan-500/25',
    hover: 'hover:border-cyan-500/40',
  },
  violet: {
    iconBox: 'bg-violet-500/12 text-violet-400 border-violet-500/30',
    badge: 'text-violet-300 bg-violet-500/10 border-violet-500/25',
    hover: 'hover:border-violet-500/40',
  },
  emerald: {
    iconBox: 'bg-emerald-500/12 text-emerald-400 border-emerald-500/30',
    badge: 'text-emerald-300 bg-emerald-500/10 border-emerald-500/25',
    hover: 'hover:border-emerald-500/40',
  },
  amber: {
    iconBox: 'bg-amber-500/12 text-amber-400 border-amber-500/30',
    badge: 'text-amber-300 bg-amber-500/10 border-amber-500/25',
    hover: 'hover:border-amber-500/40',
  },
  crimson: {
    iconBox: 'bg-red-500/12 text-red-400 border-red-500/30',
    badge: 'text-red-300 bg-red-500/10 border-red-500/25',
    hover: 'hover:border-red-500/40',
  },
  slate: {
    iconBox: 'bg-slate-500/12 text-slate-300 border-slate-500/30',
    badge: 'text-slate-300 bg-slate-500/10 border-slate-500/25',
    hover: 'hover:border-slate-500/50',
  },
}

export const KPI_ICONS = {
  events: Activity,
  threats: ShieldAlert,
  investigations: SearchCheck,
  sessions: Radio,
  approvals: Clock,
  accuracy: CheckCircle2,
}

export function KpiCards({ items }: KpiCardsProps) {
  return (
    <section
      aria-label="Key Performance Metrics"
      className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3"
    >
      {items.map((item) => {
        const Icon = item.icon
        const style = ACCENT_STYLES[item.accent]
        return (
          <div
            key={item.id}
            className={`sail-card group p-4 transition-all duration-200 hover:-translate-y-0.5 ${style.hover}`}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-xs font-medium text-slate-400">{item.label}</p>
                <p className="mt-1.5 font-mono text-2xl font-bold tracking-tight text-slate-100">
                  {item.value}
                </p>
              </div>
              <div
                className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border ${style.iconBox}`}
              >
                <Icon className="h-5 w-5" />
              </div>
            </div>

            <div className="mt-3 flex items-center justify-between gap-2">
              <span className="truncate text-[11px] text-slate-400">
                {item.sublabel}
              </span>
              {item.badge && (
                <span
                  className={`shrink-0 rounded-md border px-1.5 py-0.5 font-mono text-[10px] font-medium ${style.badge}`}
                >
                  {item.badge}
                </span>
              )}
            </div>
          </div>
        )
      })}
    </section>
  )
}
