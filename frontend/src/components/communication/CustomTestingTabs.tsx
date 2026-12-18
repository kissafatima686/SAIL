import { PenLine, Radio, Send, Sliders, Sparkles, Trash2 } from 'lucide-react'
import { useRef, useState } from 'react'
import {
  decodeSymbols,
  type CustomTelemetryInput,
  type DecodeSymbolsResponse,
} from '../../services/api'

type InputModeTab = 'text' | 'telemetry' | 'symbols'

interface CustomTestingTabsProps {
  incidentText: string
  onIncidentTextChange: (val: string) => void
  exampleScenarios: Array<{ label: string; text: string }>
  submitting: boolean
  onAnalyzeText: () => void
  onAnalyzeCustomTelemetry: (telemetry: CustomTelemetryInput) => void
  onReplaySample: () => void
}

const DEFAULT_TELEMETRY: CustomTelemetryInput = {
  device_id: 'PC-04',
  failed_logins: 28,
  requests_per_minute: 920,
  data_transfer_mb: 140,
  unusual_access: 0,
  connection_frequency: 95,
  hour_of_day: 2,
  event_duration: 240,
}

export function CustomTestingTabs({
  incidentText,
  onIncidentTextChange,
  exampleScenarios,
  submitting,
  onAnalyzeText,
  onAnalyzeCustomTelemetry,
  onReplaySample,
}: CustomTestingTabsProps) {
  const [mode, setMode] = useState<InputModeTab>('text')
  const [telemetry, setTelemetry] = useState<CustomTelemetryInput>(DEFAULT_TELEMETRY)
  const [symbols, setSymbols] = useState<[number, number, number, number]>([9, 6, 7, 5])
  const [decoding, setDecoding] = useState(false)
  const [decodeErr, setDecodeErr] = useState<string | null>(null)
  const [decodeResult, setDecodeResult] = useState<DecodeSymbolsResponse | null>(null)
  const textareaRef = useRef<HTMLTextAreaElement | null>(null)

  const isCustomProblem =
    !exampleScenarios.some((ex) => ex.text.trim() === incidentText.trim())

  const handleDecodeSymbols = async () => {
    setDecoding(true)
    setDecodeErr(null)
    try {
      const res = await decodeSymbols(symbols)
      setDecodeResult(res)
    } catch (err) {
      setDecodeErr(err instanceof Error ? err.message : 'Unable to decode symbols')
    } finally {
      setDecoding(false)
    }
  }

  return (
    <section className="sail-panel p-5 space-y-4">
      {/* Mode Switcher — clearly distinguished color-coded tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-sail-border/70 pb-4">
        <h3 className="text-sm font-semibold text-slate-100">
          Test Custom Security Incidents &amp; Signals
        </h3>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button
            type="button"
            onClick={() => setMode('text')}
            className={`inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 font-medium transition-all ${
              mode === 'text'
                ? 'border-cyan-400/70 bg-cyan-500/20 text-cyan-200 shadow-[0_0_12px_rgba(6,182,212,0.22)]'
                : 'border-sail-border bg-sail-bg/80 text-slate-400 hover:border-cyan-500/40 hover:text-cyan-200'
            }`}
          >
            <span className={`h-2 w-2 rounded-full ${mode === 'text' ? 'bg-cyan-400' : 'bg-cyan-500/40'}`} />
            <Sparkles className="h-3.5 w-3.5" />
            Free-Text Incident
          </button>

          <button
            type="button"
            onClick={() => setMode('telemetry')}
            className={`inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 font-medium transition-all ${
              mode === 'telemetry'
                ? 'border-amber-400/70 bg-amber-500/20 text-amber-200 shadow-[0_0_12px_rgba(245,158,11,0.22)]'
                : 'border-sail-border bg-sail-bg/80 text-slate-400 hover:border-amber-500/40 hover:text-amber-200'
            }`}
          >
            <span className={`h-2 w-2 rounded-full ${mode === 'telemetry' ? 'bg-amber-400' : 'bg-amber-500/40'}`} />
            <Sliders className="h-3.5 w-3.5" />
            Custom Telemetry
          </button>

          <button
            type="button"
            onClick={() => setMode('symbols')}
            className={`inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 font-medium transition-all ${
              mode === 'symbols'
                ? 'border-violet-400/70 bg-violet-500/20 text-violet-200 shadow-[0_0_12px_rgba(139,92,246,0.25)]'
                : 'border-sail-border bg-sail-bg/80 text-slate-400 hover:border-violet-500/40 hover:text-violet-200'
            }`}
          >
            <span className={`h-2 w-2 rounded-full ${mode === 'symbols' ? 'bg-violet-400' : 'bg-violet-500/40'}`} />
            <Radio className="h-3.5 w-3.5" />
            Decode Symbols (Agent B)
          </button>
        </div>
      </div>

      {/* MODE 1: Free-Text Incident */}
      {mode === 'text' && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[10px] font-mono uppercase tracking-wider text-slate-500">
              Quick Select:
            </span>
            <button
              type="button"
              onClick={() => {
                onIncidentTextChange('')
                window.setTimeout(() => textareaRef.current?.focus(), 0)
              }}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-semibold transition-all ${
                isCustomProblem
                  ? 'border-emerald-400/75 bg-emerald-500/20 text-emerald-200 shadow-[0_0_10px_rgba(16,185,129,0.22)]'
                  : 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300 hover:border-emerald-400/60 hover:bg-emerald-500/15'
              }`}
            >
              <PenLine className="h-3 w-3" />
              Write Your Problem
            </button>
            {exampleScenarios.map((ex, idx) => {
              const isSelected = incidentText.trim() === ex.text.trim()
              const palettes = [
                {
                  dot: 'bg-rose-400',
                  active: 'border-rose-400/70 bg-rose-500/20 text-rose-200',
                  idle: 'border-rose-500/25 bg-rose-500/5 text-slate-300 hover:border-rose-400/50 hover:text-rose-200',
                },
                {
                  dot: 'bg-amber-400',
                  active: 'border-amber-400/70 bg-amber-500/20 text-amber-200',
                  idle: 'border-amber-500/25 bg-amber-500/5 text-slate-300 hover:border-amber-400/50 hover:text-amber-200',
                },
                {
                  dot: 'bg-cyan-400',
                  active: 'border-cyan-400/70 bg-cyan-500/20 text-cyan-200',
                  idle: 'border-cyan-500/25 bg-cyan-500/5 text-slate-300 hover:border-cyan-400/50 hover:text-cyan-200',
                },
                {
                  dot: 'bg-violet-400',
                  active: 'border-violet-400/70 bg-violet-500/20 text-violet-200',
                  idle: 'border-violet-500/25 bg-violet-500/5 text-slate-300 hover:border-violet-400/50 hover:text-violet-200',
                },
              ]
              const p = palettes[idx % palettes.length]
              return (
                <button
                  key={ex.label}
                  type="button"
                  onClick={() => onIncidentTextChange(ex.text)}
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-medium transition-all ${
                    isSelected ? p.active : p.idle
                  }`}
                >
                  <span className={`h-1.5 w-1.5 rounded-full ${p.dot}`} />
                  {ex.label}
                </button>
              )
            })}
          </div>

          <textarea
            ref={textareaRef}
            rows={3}
            value={incidentText}
            onChange={(e) => onIncidentTextChange(e.target.value)}
            placeholder="Write your own network problem or suspicious activity here (e.g. 'Someone is trying wrong passwords repeatedly on SRV-01' or 'PC-02 is uploading a huge unexpected file')..."
            className="w-full rounded-xl border border-sail-border bg-sail-bg/90 p-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-cyan-500/60 focus:outline-none focus:ring-1 focus:ring-cyan-500/40"
          />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <button
              type="button"
              onClick={() => onIncidentTextChange('')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border px-3 py-1.5 text-xs text-slate-400 hover:border-slate-600 hover:text-slate-200"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear
            </button>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={onReplaySample}
                className="inline-flex items-center gap-1.5 rounded-lg border border-violet-500/35 bg-violet-500/10 px-3 py-2 text-xs font-medium text-violet-300 hover:bg-violet-500/20"
              >
                Replay Recorded Test Sample
              </button>
              <button
                type="button"
                disabled={submitting || !incidentText.trim()}
                onClick={onAnalyzeText}
                className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 shadow-glow-cyan transition-colors hover:bg-cyan-400 disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" />
                {submitting ? 'Running Neural Agents...' : 'Analyze Incident'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MODE 2: Custom Numerical Telemetry Builder */}
      {mode === 'telemetry' && (
        <div className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
            <label className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <span className="text-[11px] text-slate-400">Simulated Device</span>
              <select
                value={telemetry.device_id}
                onChange={(e) =>
                  setTelemetry({ ...telemetry, device_id: e.target.value })
                }
                className="mt-1.5 w-full rounded border border-sail-border bg-sail-panel px-2 py-1 font-mono text-slate-100"
              >
                <option value="PC-01">PC-01 (Engineering)</option>
                <option value="PC-02">PC-02 (Operations)</option>
                <option value="PC-03">PC-03 (Finance)</option>
                <option value="PC-04">PC-04 (IT Admin)</option>
                <option value="SRV-01">SRV-01 (Internal Server)</option>
              </select>
            </label>

            <label className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <div className="flex justify-between text-[11px]">
                <span className="text-slate-400">Failed Logins</span>
                <span className="font-mono text-cyan-300">{telemetry.failed_logins}</span>
              </div>
              <input
                type="range"
                min={0}
                max={60}
                value={telemetry.failed_logins}
                onChange={(e) =>
                  setTelemetry({ ...telemetry, failed_logins: Number(e.target.value) })
                }
                className="mt-2 w-full accent-cyan-400"
              />
            </label>

            <label className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <div className="flex justify-between text-[11px]">
                <span className="text-slate-400">Requests / Min</span>
                <span className="font-mono text-cyan-300">{telemetry.requests_per_minute}</span>
              </div>
              <input
                type="range"
                min={5}
                max={1500}
                step={5}
                value={telemetry.requests_per_minute}
                onChange={(e) =>
                  setTelemetry({
                    ...telemetry,
                    requests_per_minute: Number(e.target.value),
                  })
                }
                className="mt-2 w-full accent-cyan-400"
              />
            </label>

            <label className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <div className="flex justify-between text-[11px]">
                <span className="text-slate-400">Data Transfer (MB)</span>
                <span className="font-mono text-cyan-300">{telemetry.data_transfer_mb}</span>
              </div>
              <input
                type="range"
                min={1}
                max={2500}
                step={10}
                value={telemetry.data_transfer_mb}
                onChange={(e) =>
                  setTelemetry({
                    ...telemetry,
                    data_transfer_mb: Number(e.target.value),
                  })
                }
                className="mt-2 w-full accent-cyan-400"
              />
            </label>

            <label className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <div className="flex justify-between text-[11px]">
                <span className="text-slate-400">Conn. Frequency</span>
                <span className="font-mono text-cyan-300">{telemetry.connection_frequency}</span>
              </div>
              <input
                type="range"
                min={1}
                max={280}
                value={telemetry.connection_frequency}
                onChange={(e) =>
                  setTelemetry({
                    ...telemetry,
                    connection_frequency: Number(e.target.value),
                  })
                }
                className="mt-2 w-full accent-cyan-400"
              />
            </label>

            <label className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <div className="flex justify-between text-[11px]">
                <span className="text-slate-400">Hour of Day (0–23)</span>
                <span className="font-mono text-cyan-300">{telemetry.hour_of_day}:00</span>
              </div>
              <input
                type="range"
                min={0}
                max={23}
                value={telemetry.hour_of_day}
                onChange={(e) =>
                  setTelemetry({ ...telemetry, hour_of_day: Number(e.target.value) })
                }
                className="mt-2 w-full accent-cyan-400"
              />
            </label>

            <label className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <div className="flex justify-between text-[11px]">
                <span className="text-slate-400">Duration (sec)</span>
                <span className="font-mono text-cyan-300">{telemetry.event_duration}s</span>
              </div>
              <input
                type="range"
                min={5}
                max={1000}
                step={5}
                value={telemetry.event_duration}
                onChange={(e) =>
                  setTelemetry({ ...telemetry, event_duration: Number(e.target.value) })
                }
                className="mt-2 w-full accent-cyan-400"
              />
            </label>

            <label className="flex items-center justify-between rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
              <span className="text-[11px] text-slate-300">Unusual Resource Access</span>
              <input
                type="checkbox"
                checked={telemetry.unusual_access === 1}
                onChange={(e) =>
                  setTelemetry({ ...telemetry, unusual_access: e.target.checked ? 1 : 0 })
                }
                className="h-4 w-4 accent-cyan-400"
              />
            </label>
          </div>

          <div className="flex justify-end">
            <button
              type="button"
              disabled={submitting}
              onClick={() => onAnalyzeCustomTelemetry(telemetry)}
              className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 shadow-glow-cyan hover:bg-cyan-400 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              {submitting ? 'Running Neural Pipeline...' : 'Run Custom Telemetry Through Agents'}
            </button>
          </div>
        </div>
      )}

      {/* MODE 3: Manual Symbol Decoder (Direct Agent B Testing) */}
      {mode === 'symbols' && (
        <div className="space-y-4 text-xs">
          <p className="text-slate-400">
            Enter any 4 discrete symbol integers (<code className="font-mono text-violet-300">0–15</code>, or{' '}
            <code className="font-mono text-amber-300">-1</code> to test symbol dropout) and observe what your trained{' '}
            <strong className="text-violet-300">Agent B (Receiver)</strong> predicts.
          </p>

          <div className="flex flex-wrap items-center gap-3">
            {symbols.map((val, idx) => (
              <label key={idx} className="flex flex-col gap-1">
                <span className="font-mono text-[10px] text-slate-400">
                  Slot {idx + 1}
                </span>
                <input
                  type="number"
                  min={-1}
                  max={15}
                  value={val}
                  onChange={(e) => {
                    const next = [...symbols] as [number, number, number, number]
                    next[idx] = Math.max(-1, Math.min(15, Number(e.target.value)))
                    setSymbols(next)
                  }}
                  className="w-20 rounded-lg border border-violet-500/40 bg-sail-bg px-3 py-2 text-center font-mono text-base font-bold text-violet-200 focus:border-violet-400 focus:outline-none"
                />
              </label>
            ))}

            <button
              type="button"
              disabled={decoding}
              onClick={() => void handleDecodeSymbols()}
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-violet-500 px-4 py-2.5 text-xs font-semibold text-white shadow-glow-violet hover:bg-violet-400 disabled:opacity-50"
            >
              <Radio className="h-3.5 w-3.5" />
              {decoding ? 'Decoding...' : 'Decode With Agent B'}
            </button>
          </div>

          {decodeErr && (
            <p className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-red-200">
              {decodeErr}
            </p>
          )}

          {decodeResult && (
            <div className="grid gap-3 rounded-xl border border-violet-500/35 bg-violet-500/5 p-4 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <p className="text-[10px] text-slate-400">Predicted Threat</p>
                <p className="mt-0.5 font-semibold text-slate-100">
                  {decodeResult.decoded.threat_display} ({(decodeResult.decoded.threat_confidence * 100).toFixed(1)}%)
                </p>
              </div>
              <div>
                <p className="text-[10px] text-slate-400">Predicted Risk</p>
                <p className="mt-0.5 font-mono font-bold uppercase text-amber-300">
                  {decodeResult.decoded.risk_display} ({(decodeResult.decoded.risk_confidence * 100).toFixed(1)}%)
                </p>
              </div>
              <div>
                <p className="text-[10px] text-slate-400">Predicted Device</p>
                <p className="mt-0.5 font-mono font-bold text-cyan-300">
                  {decodeResult.decoded.predicted_device} ({(decodeResult.decoded.device_confidence * 100).toFixed(1)}%)
                </p>
              </div>
              <div>
                <p className="text-[10px] text-slate-400">Recommended Solution</p>
                <p className="mt-0.5 font-semibold text-emerald-300">
                  {decodeResult.recommendation.action_display}
                </p>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
