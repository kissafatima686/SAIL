import { FlaskConical, Info, RefreshCw, ShieldCheck } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  InfoDetailModal,
  type SectionDetailInfo,
} from '../components/common/InfoDetailModal'
import { fetchReports, type ReportsResponse } from '../services/api'

const EXPERIMENT_DETAILS: Record<string, SectionDetailInfo> = {
  corruption: {
    title: 'Symbol Corruption Robustness (0% – 50%)',
    category: 'Experiment',
    purpose: [
      'Tests if Doss can still understand Oona when digits get changed by noise.',
      'Checks real-world reliability over a noisy channel.',
    ],
    outcome: [
      'At 25% corruption: SAIL gets 60.94% vs Manual Codebook 37.94%.',
      'SAIL beats Manual Codebook by +23.0% because it spreads info across all 4 slots.',
    ],
    algorithm: [
      'Random Symbol Corruption (communication/noise.py) from 0% to 50%.',
      'Evaluated on trained PyTorch Receiver vs fixed Manual Codebook.',
    ],
  },
  dropout: {
    title: 'Symbol Dropout Robustness (0% – 50%)',
    category: 'Experiment',
    purpose: [
      'Tests what happens when some digits are missing/dropped (-1) in transit.',
      'Checks if Agent B can still predict the right threat from partial codes.',
    ],
    outcome: [
      'At 25% dropout: SAIL retains 72.11% vs Manual Codebook 53.61%.',
      '+18.5% stronger than a rigid manual protocol.',
    ],
    algorithm: [
      'Random Symbol Dropout masking (communication/channel.py).',
      'Zero-vector masking passed directly into the PyTorch Receiver MLP.',
    ],
  },
  generalization: {
    title: 'Unseen-Combination Zero-Shot Generalization',
    category: 'Experiment',
    purpose: [
      'Checks if agents truly learned rules or just memorized training examples.',
      'Hides 6 (Threat, Risk, Device) combos during training and tests them later.',
    ],
    outcome: [
      'Unseen Threat (97.65%) and Device (89.41%) generalize very well.',
      'Unseen Risk combinations drop to 0.00% (honestly reported limitation).',
    ],
    algorithm: [
      'Holdout Retraining (evaluation/generalization.py) with 6 excluded tuples.',
      'Fresh PyTorch Sender + Receiver trained from scratch.',
    ],
  },
  ablation: {
    title: 'Message-Length Ablation (L = 2, 3, 4)',
    category: 'Experiment',
    purpose: [
      'Finds the best number of digits (2, 3, or 4) for agent messages.',
      'Balances small message size with high decoding accuracy.',
    ],
    outcome: [
      'L = 2 (1.0 B) is too short to carry Threat + Risk + Device cleanly.',
      'L = 4 (2.0 B) gives the best accuracy and strong Topographic Similarity.',
    ],
    algorithm: [
      'Architecture Sweep (evaluation/experiments.py) across L = 2, 3, 4.',
      'PyTorch Straight-Through Gumbel-Softmax with fixed vocab V = 16.',
    ],
  },
}

export function Experiments() {
  const [reports, setReports] = useState<ReportsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [activeDetail, setActiveDetail] = useState<SectionDetailInfo | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setErrorMsg(null)
    try {
      const data = await fetchReports()
      setReports(data)
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : 'Backend API offline — start `python -m api.server` to inspect measured experiment results.',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadData()
  }, [loadData])

  const exp = reports?.experiments
  const noise = exp?.noise_robustness
  const gen = exp?.unseen_combination_generalization
  const ablation = exp?.message_length_ablation ?? []

  const corruptionData = noise
    ? noise.rates.map((r, i) => ({
        rate: `${Math.round(r * 100)}%`,
        SAIL_Joint: Number(
          ((noise.corruption.emergent[i]?.joint_exact_match ?? 0) * 100).toFixed(2),
        ),
        Manual_Joint: Number(
          ((noise.corruption.manual_codebook[i]?.joint_exact_match ?? 0) * 100).toFixed(2),
        ),
        SAIL_Rec: Number(
          ((noise.corruption.emergent[i]?.correct_recommendation_rate ?? 0) * 100).toFixed(2),
        ),
      }))
    : []

  const dropoutData = noise
    ? noise.rates.map((r, i) => ({
        rate: `${Math.round(r * 100)}%`,
        SAIL_Joint: Number(
          ((noise.dropout.emergent[i]?.joint_exact_match ?? 0) * 100).toFixed(2),
        ),
        Manual_Joint: Number(
          ((noise.dropout.manual_codebook[i]?.joint_exact_match ?? 0) * 100).toFixed(2),
        ),
        SAIL_Rec: Number(
          ((noise.dropout.emergent[i]?.correct_recommendation_rate ?? 0) * 100).toFixed(2),
        ),
      }))
    : []

  const genChartData = gen
    ? [
        {
          metric: 'Threat Acc',
          Seen: Number((gen.seen_test_metrics.threat_accuracy * 100).toFixed(2)),
          Unseen: Number((gen.unseen_test_metrics.threat_accuracy * 100).toFixed(2)),
        },
        {
          metric: 'Device Acc',
          Seen: Number((gen.seen_test_metrics.device_accuracy * 100).toFixed(2)),
          Unseen: Number((gen.unseen_test_metrics.device_accuracy * 100).toFixed(2)),
        },
        {
          metric: 'Risk Acc',
          Seen: Number((gen.seen_test_metrics.risk_accuracy * 100).toFixed(2)),
          Unseen: Number((gen.unseen_test_metrics.risk_accuracy * 100).toFixed(2)),
        },
        {
          metric: 'Joint Match',
          Seen: Number((gen.seen_test_metrics.joint_exact_match * 100).toFixed(2)),
          Unseen: Number((gen.unseen_test_metrics.joint_exact_match * 100).toFixed(2)),
        },
        {
          metric: 'Rec Rate',
          Seen: Number((gen.seen_test_metrics.correct_recommendation_rate * 100).toFixed(2)),
          Unseen: Number((gen.unseen_test_metrics.correct_recommendation_rate * 100).toFixed(2)),
        },
      ]
    : []

  const ablationChartData = ablation.map((row) => ({
    label: `L=${row.message_length} (${row.avg_message_bytes}B)`,
    Threat: Number((row.threat_accuracy * 100).toFixed(2)),
    Device: Number((row.device_accuracy * 100).toFixed(2)),
    Risk: Number((row.risk_accuracy * 100).toFixed(2)),
    Joint: Number((row.joint_exact_match * 100).toFixed(2)),
  }))

  return (
    <div className="space-y-6">
      {/* Compact Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-violet-500/35 bg-violet-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-violet-300">
          <FlaskConical className="h-3 w-3" />
          SEED = 42 · MEASURED RESULTS
        </span>

        <button
          type="button"
          onClick={() => void loadData()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-cyan-500/40"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Reload Results
        </button>
      </div>

      {errorMsg && (
        <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-xs text-amber-200">
          {errorMsg}
        </div>
      )}

      {/* C. Communication Noise Robustness Sweeps */}
      {noise && (
        <section className="grid gap-4 lg:grid-cols-2">
          <div className="sail-panel p-5">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-slate-100">
                Symbol Corruption Robustness (0% – 50%)
              </h3>
              <button
                type="button"
                onClick={() => setActiveDetail(EXPERIMENT_DETAILS.corruption)}
                className="inline-flex items-center gap-1 rounded-md border border-violet-500/35 bg-violet-500/10 px-2 py-1 text-[10px] font-semibold text-violet-300 hover:bg-violet-500/20"
              >
                <Info className="h-3 w-3" />
                Details
              </button>
            </div>
            <p className="mb-3 text-xs text-slate-400">
              SAIL beats rigid Manual Codebook by <strong className="text-emerald-300">+23.0%</strong> at 25% corruption via learned redundancy.
            </p>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={corruptionData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                  <XAxis dataKey="rate" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis domain={[0, 100]} stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <Tooltip
                    formatter={(v: number) => `${v}%`}
                    contentStyle={{
                      backgroundColor: '#0c1425',
                      borderColor: '#1e2e4f',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line type="monotone" dataKey="SAIL_Joint" name="SAIL Joint Match" stroke="#06b6d4" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="SAIL_Rec" name="SAIL Rec Rate" stroke="#10b981" strokeWidth={2} strokeDasharray="4 4" />
                  <Line type="monotone" dataKey="Manual_Joint" name="Manual Codebook Joint" stroke="#f59e0b" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="sail-panel p-5">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-slate-100">
                Symbol Dropout Robustness (0% – 50%)
              </h3>
              <button
                type="button"
                onClick={() => setActiveDetail(EXPERIMENT_DETAILS.dropout)}
                className="inline-flex items-center gap-1 rounded-md border border-violet-500/35 bg-violet-500/10 px-2 py-1 text-[10px] font-semibold text-violet-300 hover:bg-violet-500/20"
              >
                <Info className="h-3 w-3" />
                Details
              </button>
            </div>
            <p className="mb-3 text-xs text-slate-400">
              SAIL retains <strong className="text-emerald-300">72.11%</strong> joint match at 25% symbol loss vs. 53.61% for Manual Codebook.
            </p>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={dropoutData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                  <XAxis dataKey="rate" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis domain={[0, 100]} stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <Tooltip
                    formatter={(v: number) => `${v}%`}
                    contentStyle={{
                      backgroundColor: '#0c1425',
                      borderColor: '#1e2e4f',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line type="monotone" dataKey="SAIL_Joint" name="SAIL Joint Match" stroke="#8b5cf6" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="SAIL_Rec" name="SAIL Rec Rate" stroke="#10b981" strokeWidth={2} strokeDasharray="4 4" />
                  <Line type="monotone" dataKey="Manual_Joint" name="Manual Codebook Joint" stroke="#f59e0b" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </section>
      )}

      {/* D. Unseen-Combination Generalization Experiment */}
      {gen && (
        <section className="sail-panel p-5 space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h3 className="text-sm font-semibold text-slate-100">
                Unseen-Combination Zero-Shot Generalization (6 Holdout Tuples)
              </h3>
              <p className="text-xs text-slate-400">
                Seen test events (n={gen.test_seen_count}) vs. completely unseen{' '}
                <code className="font-mono">(threat, risk, device)</code> combinations (n={gen.test_unseen_count}).
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 font-mono text-[11px] text-cyan-300">
                Unseen Threat: {(gen.unseen_test_metrics.threat_accuracy * 100).toFixed(1)}% · Device: {(gen.unseen_test_metrics.device_accuracy * 100).toFixed(1)}%
              </span>
              <button
                type="button"
                onClick={() => setActiveDetail(EXPERIMENT_DETAILS.generalization)}
                className="inline-flex items-center gap-1 rounded-md border border-violet-500/35 bg-violet-500/10 px-2 py-1 text-[10px] font-semibold text-violet-300 hover:bg-violet-500/20"
              >
                <Info className="h-3 w-3" />
                Details
              </button>
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <div className="h-60 lg:col-span-2">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={genChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                  <XAxis dataKey="metric" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis domain={[0, 105]} stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <Tooltip
                    formatter={(v: number) => `${v}%`}
                    contentStyle={{
                      backgroundColor: '#0c1425',
                      borderColor: '#1e2e4f',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Bar dataKey="Seen" name="Seen Combos" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Unseen" name="Unseen Holdout" fill="#ef4444" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="space-y-3 text-xs">
              <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
                <p className="mb-1.5 font-semibold text-slate-200">
                  Excluded Holdout Combinations
                </p>
                <ul className="space-y-1 font-mono text-[11px] text-slate-300">
                  {gen.holdout_combinations.map((combo, idx) => (
                    <li key={idx}>• ({combo.join(', ')})</li>
                  ))}
                </ul>
              </div>
              <div className="flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/5 p-3 text-[11px] text-amber-200">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                <span>{gen.limitation_note}</span>
              </div>
            </div>
          </div>
        </section>
      )}

      {/* A. Message-Length Ablation (L = 2, 3, 4) */}
      {ablation.length > 0 && (
        <section className="sail-panel p-5 space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-slate-100">
                Message-Length Ablation (Vocab Size = 16, 25 Epochs)
              </h3>
              <p className="text-xs text-slate-400">
                Shows channel capacity threshold: L=2 (1.0 B) is too narrow for all 3 attributes, while L=3 and L=4 unlock near-100% device &amp; threat reconstruction.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setActiveDetail(EXPERIMENT_DETAILS.ablation)}
              className="inline-flex items-center gap-1 rounded-md border border-violet-500/35 bg-violet-500/10 px-2 py-1 text-[10px] font-semibold text-violet-300 hover:bg-violet-500/20"
            >
              <Info className="h-3 w-3" />
              Details
            </button>
          </div>

          <div className="grid gap-4 lg:grid-cols-2 items-center">
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={ablationChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                  <XAxis dataKey="label" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis domain={[0, 105]} stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <Tooltip
                    formatter={(v: number) => `${v}%`}
                    contentStyle={{
                      backgroundColor: '#0c1425',
                      borderColor: '#1e2e4f',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Bar dataKey="Threat" fill="#10b981" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Device" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Risk" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Joint" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead className="border-b border-sail-border/70 text-[11px] text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Length</th>
                    <th className="py-2 pr-3">Bytes</th>
                    <th className="py-2 pr-3">Device</th>
                    <th className="py-2 pr-3">Joint</th>
                    <th className="py-2">TopSim</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-sail-border/50">
                  {ablation.map((row) => (
                    <tr key={row.message_length}>
                      <td className="py-2.5 pr-3 font-bold text-cyan-300">L = {row.message_length}</td>
                      <td className="py-2.5 pr-3 text-slate-300">{row.avg_message_bytes.toFixed(1)} B</td>
                      <td className="py-2.5 pr-3 text-emerald-300">{(row.device_accuracy * 100).toFixed(2)}%</td>
                      <td className="py-2.5 pr-3 text-violet-300 font-bold">{(row.joint_exact_match * 100).toFixed(2)}%</td>
                      <td className="py-2.5 text-slate-200">{row.topographic_similarity.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="flex items-center gap-2 border-t border-sail-border/70 pt-3 text-[11px] text-slate-400">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            <span>
              Reproduce all experiments locally anytime via{' '}
              <code className="font-mono text-cyan-300">python -m evaluation.experiments</code>.
            </span>
          </div>
        </section>
      )}
      <InfoDetailModal
        detail={activeDetail}
        onClose={() => setActiveDetail(null)}
      />
    </div>
  )
}
