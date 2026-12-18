import { useMemo, useState } from 'react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

type TimeRange = '24h' | '7d' | '30d'

interface ThreatChartsProps {
  liveCommunicationCount: number
  backendLive: boolean
}

const SERIES_BY_RANGE: Record<
  TimeRange,
  Array<{ label: string; normal: number; suspicious: number; critical: number }>
> = {
  '24h': [
    { label: '00:00', normal: 28, suspicious: 9, critical: 2 },
    { label: '04:00', normal: 22, suspicious: 14, critical: 4 },
    { label: '08:00', normal: 54, suspicious: 11, critical: 1 },
    { label: '12:00', normal: 68, suspicious: 16, critical: 3 },
    { label: '16:00', normal: 61, suspicious: 18, critical: 5 },
    { label: '20:00', normal: 39, suspicious: 15, critical: 4 },
    { label: 'Now', normal: 44, suspicious: 12, critical: 3 },
  ],
  '7d': [
    { label: 'Mon', normal: 480, suspicious: 162, critical: 34 },
    { label: 'Tue', normal: 510, suspicious: 174, critical: 41 },
    { label: 'Wed', normal: 465, suspicious: 188, critical: 49 },
    { label: 'Thu', normal: 530, suspicious: 155, critical: 32 },
    { label: 'Fri', normal: 495, suspicious: 196, critical: 53 },
    { label: 'Sat', normal: 310, suspicious: 142, critical: 38 },
    { label: 'Sun', normal: 345, suspicious: 138, critical: 29 },
  ],
  '30d': [
    { label: 'Wk 1', normal: 1180, suspicious: 410, critical: 92 },
    { label: 'Wk 2', normal: 1240, suspicious: 445, critical: 108 },
    { label: 'Wk 3', normal: 1195, suspicious: 462, critical: 116 },
    { label: 'Wk 4', normal: 1210, suspicious: 430, critical: 98 },
  ],
}

// Mirrors SAIL's actual documented 6-class synthetic dataset distribution (12,000 events)
const THREAT_DISTRIBUTION = [
  { name: 'Normal Activity', value: 40, color: '#10b981' },
  { name: 'Login Anomaly', value: 12, color: '#06b6d4' },
  { name: 'Unusual Traffic', value: 12, color: '#8b5cf6' },
  { name: 'Data Transfer', value: 12, color: '#f59e0b' },
  { name: 'Suspicious Access', value: 12, color: '#ec4899' },
  { name: 'Suspicious Conn.', value: 12, color: '#ef4444' },
]

export function ThreatCharts({
  liveCommunicationCount,
  backendLive,
}: ThreatChartsProps) {
  const [range, setRange] = useState<TimeRange>('24h')

  const timeSeriesData = useMemo(() => {
    const base = SERIES_BY_RANGE[range]
    if (!liveCommunicationCount || range !== '24h') return base
    return base.map((pt, idx) =>
      idx === base.length - 1
        ? { ...pt, suspicious: pt.suspicious + liveCommunicationCount }
        : pt,
    )
  }, [range, liveCommunicationCount])

  return (
    <section className="grid gap-4 lg:grid-cols-3">
      {/* Time-Series Threat Activity Chart */}
      <div className="sail-panel p-5 lg:col-span-2">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-slate-100">
              Simulated Threat Activity
            </h3>
            <p className="text-xs text-slate-400">
              {backendLive
                ? 'Simulated network profile + live logged exchanges'
                : 'Simulated demonstration profile (connect backend for live counts)'}
            </p>
          </div>

          <div className="flex items-center rounded-lg border border-sail-border bg-sail-bg p-0.5 text-xs">
            {(['24h', '7d', '30d'] as TimeRange[]).map((opt) => (
              <button
                key={opt}
                type="button"
                onClick={() => setRange(opt)}
                className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                  range === opt
                    ? 'bg-cyan-500/20 text-cyan-300'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {opt === '24h' ? '24 Hours' : opt === '7d' ? '7 Days' : '30 Days'}
              </button>
            ))}
          </div>
        </div>

        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={timeSeriesData}
              margin={{ top: 6, right: 12, left: -16, bottom: 0 }}
            >
              <defs>
                <linearGradient id="gradNormal" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="gradSusp" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#06b6d4" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="gradCrit" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ef4444" stopOpacity={0.45} />
                  <stop offset="95%" stopColor="#ef4444" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
              <XAxis
                dataKey="label"
                stroke="#64748b"
                tick={{ fill: '#94a3b8', fontSize: 11 }}
              />
              <YAxis
                stroke="#64748b"
                tick={{ fill: '#94a3b8', fontSize: 11 }}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0c1425',
                  borderColor: '#1e2e4f',
                  borderRadius: '10px',
                  fontSize: '12px',
                  color: '#e2e8f0',
                }}
              />
              <Area
                type="monotone"
                dataKey="normal"
                name="Normal Events"
                stroke="#10b981"
                strokeWidth={2}
                fill="url(#gradNormal)"
              />
              <Area
                type="monotone"
                dataKey="suspicious"
                name="Suspicious Events"
                stroke="#06b6d4"
                strokeWidth={2}
                fill="url(#gradSusp)"
              />
              <Area
                type="monotone"
                dataKey="critical"
                name="Critical Threats"
                stroke="#ef4444"
                strokeWidth={2}
                fill="url(#gradCrit)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Threat Distribution Donut Chart */}
      <div className="sail-panel flex flex-col p-5">
        <div className="mb-2">
          <h3 className="text-sm font-semibold text-slate-100">
            Threat Distribution
          </h3>
          <p className="text-xs text-slate-400">
            6 unified SAIL behavioral classes (%)
          </p>
        </div>

        <div className="h-44 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={THREAT_DISTRIBUTION}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={44}
                outerRadius={70}
                paddingAngle={2}
                stroke="#0c1425"
                strokeWidth={2}
              >
                {THREAT_DISTRIBUTION.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip
                formatter={(val: number) => `${val}%`}
                contentStyle={{
                  backgroundColor: '#0c1425',
                  borderColor: '#1e2e4f',
                  borderRadius: '10px',
                  fontSize: '12px',
                  color: '#e2e8f0',
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1.5 text-[11px]">
          {THREAT_DISTRIBUTION.map((item) => (
            <div key={item.name} className="flex items-center justify-between gap-1.5">
              <span className="flex items-center gap-1.5 truncate text-slate-300">
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-sm"
                  style={{ backgroundColor: item.color }}
                />
                <span className="truncate">{item.name}</span>
              </span>
              <span className="font-mono text-slate-400">{item.value}%</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
