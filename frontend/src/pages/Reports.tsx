import {
  BarChart3,
  FileSpreadsheet,
  Info,
  Printer,
  RefreshCw,
} from 'lucide-react'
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

const REPORT_DETAILS: Record<string, SectionDetailInfo> = {
  detection: {
    title: 'Detection Performance (Test Set)',
    category: 'Report',
    purpose: [
      'Checks how accurately SAIL spots unusual network activity.',
      'Tests threat classification before Agent A sends any code.',
    ],
    outcome: [
      'Tested on 1,800 unseen events from test.csv.',
      'Isolation Forest F1: 98.37% · Random Forest Macro-F1: 99.77%.',
      'Gives Agent A clean, reliable inputs to encode.',
    ],
    algorithm: [
      'Isolation Forest — finds abnormal events (trained on normal data).',
      'Random Forest — classifies events into 6 threat types.',
    ],
  },
  confusion: {
    title: 'Threat Classifier Confusion Matrix (6 Classes)',
    category: 'Report',
    purpose: [
      'Compares the real threat type vs what the model predicted.',
      'Checks if any specific threat class is being confused with another.',
    ],
    outcome: [
      'Bright diagonal boxes = correct predictions.',
      'Almost all 1,800 test events sit on the diagonal (very few mistakes).',
    ],
    algorithm: [
      'Scikit-learn Random Forest Classifier (200 decision trees).',
      'Evaluated on isolated test data with no training overlap.',
    ],
  },
  loss: {
    title: 'Emergent Communication Loss Curve',
    category: 'Report',
    purpose: [
      'Tracks how much error Oona and Doss make during training.',
      'Checks whether both agents actually learn over 60 epochs.',
    ],
    outcome: [
      'Train Loss and Validation Loss both drop smoothly.',
      'Proves the two agents learned a shared code without overfitting.',
    ],
    algorithm: [
      'Two small PyTorch neural networks (Sender + Receiver) trained from scratch.',
      'Straight-Through Gumbel-Softmax + Cross-Entropy Loss.',
    ],
  },
  receiverAcc: {
    title: 'Agent B Receiver Reconstruction Accuracy',
    category: 'Report',
    purpose: [
      'Measures how well Doss (Agent B) understands Oona’s 4-digit code.',
      'Doss only sees the 4 digits — never the raw network data.',
    ],
    outcome: [
      'Before training: only 1.00% joint accuracy (random guessing).',
      'After 60 epochs: jumps to 87.56% joint accuracy (best epoch 58).',
    ],
    algorithm: [
      'Joint Sender–Receiver Communication Game in PyTorch.',
      'Adam optimizer with 3 output heads (Threat, Risk, Device).',
    ],
  },
  protocolAcc: {
    title: '3-Way Protocol Accuracy Comparison',
    category: 'Report',
    purpose: [
      'Compares our learned secret language with English and a manual codebook.',
      'Checks if compact 4-digit codes lose accuracy.',
    ],
    outcome: [
      'SAIL reaches 99.67% Threat, 100% Device, and 92.94% correct actions.',
      'Almost matches full English while using a learned secret code.',
    ],
    algorithm: [
      'Method A: Natural Language (English messages).',
      'Method B: Fixed Manual Codebook.',
      'Method C: SAIL Trained Neural Agents (4 symbols, V=16).',
    ],
  },
  messageSize: {
    title: 'Message Size Efficiency (Bytes)',
    category: 'Report',
    purpose: [
      'Compares how much data each method sends per alert.',
      'Lower bytes = faster, lighter communication.',
    ],
    outcome: [
      'Natural Language: 42.6 Bytes · Manual Code: 8.0 Bytes.',
      'SAIL Emergent: only 2.0 Bytes (16 bits) — 21.3× smaller than English.',
    ],
    algorithm: [
      '4 discrete symbols × 4 bits each (vocab size 16) = 16 bits (2 Bytes).',
    ],
  },
  benchmarkTable: {
    title: 'Measured 3-Way Protocol Benchmark Table',
    category: 'Report',
    purpose: [
      'Shows all final test numbers in one clear side-by-side table.',
      'Makes it easy to compare accuracy, size, and sample messages.',
    ],
    outcome: [
      'Honest comparison of all 3 methods on the exact same 1,800 test events.',
      'Highlights both strengths (compact, fast) and small trade-offs.',
    ],
    algorithm: [
      'Automated evaluation pipeline (evaluation/experiments.py) on test.csv.',
    ],
  },
}

const THREAT_LABELS = [
  'Normal',
  'Login',
  'Traffic',
  'Data Xfer',
  'Access',
  'Conn.',
]

export function Reports() {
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
          : 'Backend API offline — start `python -m api.server` to load measured reports.',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadData()
  }, [loadData])

  const pc = reports?.experiments?.protocol_comparison
  const detAnom = reports?.detection?.anomaly_detection.test
  const detClf = reports?.detection?.threat_classification.test
  const train = reports?.training

  const comparisonRows = pc
    ? [
        pc.method_a_natural_language,
        pc.method_b_manual_codebook,
        pc.method_c_emergent,
      ].filter(Boolean)
    : []

  const comparisonChartData = comparisonRows.map((m) => ({
    name: m.method.includes('Natural')
      ? 'Natural Lang.'
      : m.method.includes('Manual')
        ? 'Manual Code'
        : 'SAIL Emergent',
    Threat: Number((m.threat_accuracy * 100).toFixed(2)),
    Risk: Number((m.risk_accuracy * 100).toFixed(2)),
    Device: Number((m.device_accuracy * 100).toFixed(2)),
    Joint: Number((m.joint_exact_match * 100).toFixed(2)),
    RecRate: Number((m.correct_recommendation_rate * 100).toFixed(2)),
    Bytes: m.avg_message_bytes,
  }))

  const handleExportCsv = () => {
    if (!comparisonRows.length) return
    const headers = [
      'Method',
      'Threat_Acc',
      'Risk_Acc',
      'Device_Acc',
      'Joint_Match',
      'Correct_Rec_Rate',
      'Avg_Bytes',
      'Latency_ms',
    ]
    const csv = [
      headers.join(','),
      ...comparisonRows.map((m) =>
        [
          `"${m.method}"`,
          m.threat_accuracy,
          m.risk_accuracy,
          m.device_accuracy,
          m.joint_exact_match,
          m.correct_recommendation_rate,
          m.avg_message_bytes,
          m.latency_ms_per_msg,
        ].join(','),
      ),
    ].join('\n')
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'sail_protocol_comparison_report.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-6">
      {/* Compact Export Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/35 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-emerald-300">
          MEASURED · TEST SET (n = 1,800)
        </span>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleExportCsv}
            disabled={!comparisonRows.length}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-cyan-500/40 disabled:opacity-40"
          >
            <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-400" />
            Export CSV
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-violet-500/40"
          >
            <Printer className="h-3.5 w-3.5 text-violet-400" />
            Print / Save PDF
          </button>
          <button
            type="button"
            onClick={() => void loadData()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sail-border bg-sail-panel px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-slate-500"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-xs text-amber-200">
          {errorMsg}
        </div>
      )}

      {/* A. Detection Performance Cards + 6x6 Confusion Matrix */}
      {detAnom && detClf && (
        <section className="grid gap-4 lg:grid-cols-2">
          <div className="sail-panel p-5 space-y-4">
            <div className="flex items-center justify-between gap-2">
              <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
                <BarChart3 className="h-4 w-4 text-cyan-400" />
                Detection Performance (Test Set)
              </h3>
              <button
                type="button"
                onClick={() => setActiveDetail(REPORT_DETAILS.detection)}
                className="inline-flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2 py-1 text-[10px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
              >
                <Info className="h-3 w-3" />
                Details
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
                <p className="text-[10px] text-slate-400">Isolation Forest F1 / FPR</p>
                <p className="mt-1 font-mono text-lg font-bold text-cyan-300">
                  {(detAnom.f1 * 100).toFixed(2)}%
                </p>
                <p className="font-mono text-[11px] text-slate-400">
                  FPR: {(detAnom.false_positive_rate * 100).toFixed(2)}% · Rec: {(detAnom.recall * 100).toFixed(1)}%
                </p>
              </div>
              <div className="rounded-lg border border-sail-border/70 bg-sail-bg/70 p-3">
                <p className="text-[10px] text-slate-400">Random Forest Macro-F1</p>
                <p className="mt-1 font-mono text-lg font-bold text-emerald-300">
                  {(detClf.f1_macro * 100).toFixed(2)}%
                </p>
                <p className="font-mono text-[11px] text-slate-400">
                  Acc: {(detClf.accuracy * 100).toFixed(2)}% · Prec: {(detClf.precision_macro * 100).toFixed(2)}%
                </p>
              </div>
            </div>

            {train && (
              <div className="rounded-lg border border-violet-500/30 bg-violet-500/5 p-3.5 text-xs">
                <p className="font-semibold text-violet-300">
                  Emergent Communication Training Gain (Validation)
                </p>
                <p className="mt-1 text-slate-300">
                  Untrained Joint Match:{' '}
                  <strong className="font-mono text-red-300">
                    {(train.untrained_validation.joint_exact_match * 100).toFixed(2)}%
                  </strong>{' '}
                  → Trained (Best Epoch {train.config.best_epoch}):{' '}
                  <strong className="font-mono text-emerald-300">
                    {(train.best_validation.joint_exact_match * 100).toFixed(2)}%
                  </strong>{' '}
                  in {train.training_time_seconds.toFixed(1)}s CPU ({train.best_validation.unique_messages} unique codes).
                </p>
              </div>
            )}
          </div>

          {/* 6x6 Random Forest Confusion Matrix */}
          <div className="sail-panel p-5">
            <div className="mb-3 flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-slate-100">
                Threat Classifier Confusion Matrix (Test Set, 6 Classes)
              </h3>
              <button
                type="button"
                onClick={() => setActiveDetail(REPORT_DETAILS.confusion)}
                className="inline-flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2 py-1 text-[10px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
              >
                <Info className="h-3 w-3" />
                Details
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-center font-mono text-[11px]">
                <thead>
                  <tr className="text-slate-400">
                    <th className="p-1.5 text-left">True \ Pred</th>
                    {THREAT_LABELS.map((lbl) => (
                      <th key={lbl} className="p-1.5">
                        {lbl}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {detClf.confusion_matrix.map((row, rIdx) => (
                    <tr key={THREAT_LABELS[rIdx]}>
                      <td className="p-1.5 text-left font-sans text-slate-300">
                        {THREAT_LABELS[rIdx]}
                      </td>
                      {row.map((val, cIdx) => {
                        const isDiag = rIdx === cIdx
                        const cellClass = isDiag
                          ? 'bg-cyan-500/25 text-cyan-200 font-bold border border-cyan-500/40'
                          : val > 0
                            ? 'bg-red-500/20 text-red-300 border border-red-500/30'
                            : 'bg-sail-bg/60 text-slate-600 border border-sail-border/40'
                        return (
                          <td key={cIdx} className={`p-1.5 rounded ${cellClass}`}>
                            {val}
                          </td>
                        )
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      )}

      {/* B. Training Curves (Loss & Validation Accuracy) */}
      {train && train.history.length > 0 && (
        <section className="grid gap-4 lg:grid-cols-2">
          <div className="sail-panel p-5">
            <div className="mb-3 flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-slate-100">
                Emergent Communication Loss Curve
              </h3>
              <button
                type="button"
                onClick={() => setActiveDetail(REPORT_DETAILS.loss)}
                className="inline-flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2 py-1 text-[10px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
              >
                <Info className="h-3 w-3" />
                Details
              </button>
            </div>
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={train.history}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                  <XAxis dataKey="epoch" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0c1425',
                      borderColor: '#1e2e4f',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line type="monotone" dataKey="train_loss" name="Train Loss" stroke="#06b6d4" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="val_loss" name="Val Loss" stroke="#ef4444" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="sail-panel p-5">
            <div className="mb-3 flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-slate-100">
                Agent B Receiver Reconstruction Accuracy (Validation)
              </h3>
              <button
                type="button"
                onClick={() => setActiveDetail(REPORT_DETAILS.receiverAcc)}
                className="inline-flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2 py-1 text-[10px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
              >
                <Info className="h-3 w-3" />
                Details
              </button>
            </div>
            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={train.history}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                  <XAxis dataKey="epoch" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <YAxis domain={[0, 1]} stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <Tooltip
                    formatter={(v: number) => `${(v * 100).toFixed(1)}%`}
                    contentStyle={{
                      backgroundColor: '#0c1425',
                      borderColor: '#1e2e4f',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line type="monotone" dataKey="val_threat_acc" name="Threat" stroke="#10b981" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="val_device_acc" name="Device" stroke="#06b6d4" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="val_risk_acc" name="Risk" stroke="#f59e0b" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="val_joint_exact_match" name="Joint Match" stroke="#8b5cf6" strokeWidth={2.5} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </section>
      )}

      {/* C & D. 3-Way Protocol Comparison Table & Efficiency Chart */}
      {comparisonRows.length > 0 && (
        <section className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="sail-panel p-5">
              <div className="mb-3 flex items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-slate-100">
                  3-Way Protocol Accuracy Comparison (%)
                </h3>
                <button
                  type="button"
                  onClick={() => setActiveDetail(REPORT_DETAILS.protocolAcc)}
                  className="inline-flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2 py-1 text-[10px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
                >
                  <Info className="h-3 w-3" />
                  Details
                </button>
              </div>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={comparisonChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                    <XAxis dataKey="name" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                    <YAxis domain={[0, 105]} stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#0c1425',
                        borderColor: '#1e2e4f',
                        borderRadius: '10px',
                        fontSize: '12px',
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: '11px' }} />
                    <Bar dataKey="Threat" fill="#10b981" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Risk" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Joint" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="RecRate" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="sail-panel p-5">
              <div className="mb-3 flex items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-slate-100">
                  Message Size Efficiency (Bytes — Lower is More Compact)
                </h3>
                <button
                  type="button"
                  onClick={() => setActiveDetail(REPORT_DETAILS.messageSize)}
                  className="inline-flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2 py-1 text-[10px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
                >
                  <Info className="h-3 w-3" />
                  Details
                </button>
              </div>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={comparisonChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f" />
                    <XAxis dataKey="name" stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                    <YAxis stroke="#64748b" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                    <Tooltip
                      formatter={(v: number) => `${v} Bytes`}
                      contentStyle={{
                        backgroundColor: '#0c1425',
                        borderColor: '#1e2e4f',
                        borderRadius: '10px',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="Bytes" fill="#06b6d4" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="sail-panel overflow-hidden">
            <div className="flex items-center justify-between gap-2 border-b border-sail-border/70 px-5 py-3.5">
              <h3 className="text-sm font-semibold text-slate-100">
                Measured 3-Way Protocol Benchmark Table (Test Set, n = 1,800)
              </h3>
              <button
                type="button"
                onClick={() => setActiveDetail(REPORT_DETAILS.benchmarkTable)}
                className="inline-flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2 py-1 text-[10px] font-semibold text-cyan-300 hover:bg-cyan-500/20"
              >
                <Info className="h-3 w-3" />
                Details
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-sail-border/70 bg-sail-bg/60 text-[11px] uppercase tracking-wider text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Method</th>
                    <th className="px-4 py-3">Threat</th>
                    <th className="px-4 py-3">Risk</th>
                    <th className="px-4 py-3">Device</th>
                    <th className="px-4 py-3">Joint Match</th>
                    <th className="px-4 py-3">Correct Rec</th>
                    <th className="px-4 py-3">Avg Size</th>
                    <th className="px-4 py-3">Sample Signal</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-sail-border/50 font-mono">
                  {comparisonRows.map((m) => (
                    <tr key={m.method} className="hover:bg-sail-panel/60">
                      <td className="px-4 py-3 font-sans font-semibold text-slate-100">
                        {m.method}
                      </td>
                      <td className="px-4 py-3 text-emerald-300">
                        {(m.threat_accuracy * 100).toFixed(2)}%
                      </td>
                      <td className="px-4 py-3 text-amber-300">
                        {(m.risk_accuracy * 100).toFixed(2)}%
                      </td>
                      <td className="px-4 py-3 text-cyan-300">
                        {(m.device_accuracy * 100).toFixed(2)}%
                      </td>
                      <td className="px-4 py-3 font-bold text-slate-100">
                        {(m.joint_exact_match * 100).toFixed(2)}%
                      </td>
                      <td className="px-4 py-3 text-violet-300">
                        {(m.correct_recommendation_rate * 100).toFixed(2)}%
                      </td>
                      <td className="px-4 py-3 text-cyan-200">
                        {m.avg_message_bytes.toFixed(1)} B
                      </td>
                      <td className="px-4 py-3 text-slate-300">
                        {m.sample_message}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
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
