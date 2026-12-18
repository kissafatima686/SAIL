import { Cpu, Info, Target, TrendingUp, X } from 'lucide-react'
import { useEffect } from 'react'

export interface SectionDetailInfo {
  title: string
  category: 'Report' | 'Experiment'
  purpose: string[]
  outcome: string[]
  algorithm: string[]
}

interface InfoDetailModalProps {
  detail: SectionDetailInfo | null
  onClose: () => void
}

export function InfoDetailModal({ detail, onClose }: InfoDetailModalProps) {
  useEffect(() => {
    if (!detail) return
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [detail, onClose])

  if (!detail) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="fixed inset-0" onClick={onClose} aria-hidden="true" />
      <div className="relative z-10 w-full max-w-lg rounded-2xl border border-cyan-500/40 bg-sail-surface p-5 shadow-panel">
        <div className="flex items-start justify-between gap-3 border-b border-sail-border/70 pb-3">
          <div>
            <span className="inline-flex items-center gap-1 rounded-full border border-cyan-500/35 bg-cyan-500/10 px-2 py-0.5 font-mono text-[10px] font-semibold uppercase text-cyan-300">
              <Info className="h-3 w-3" />
              {detail.category} Details
            </span>
            <h3 className="mt-1.5 text-base font-bold text-slate-100">
              {detail.title}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close details"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-sail-panel hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-4 space-y-3 text-xs">
          <div className="rounded-xl border border-sail-border/80 bg-sail-bg/75 p-3.5">
            <p className="flex items-center gap-1.5 font-semibold text-cyan-300">
              <Target className="h-3.5 w-3.5" />
              Purpose
            </p>
            <ul className="mt-1.5 space-y-1 text-slate-200 list-disc pl-4">
              {detail.purpose.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl border border-sail-border/80 bg-sail-bg/75 p-3.5">
            <p className="flex items-center gap-1.5 font-semibold text-emerald-300">
              <TrendingUp className="h-3.5 w-3.5" />
              What It Shows
            </p>
            <ul className="mt-1.5 space-y-1 text-slate-200 list-disc pl-4">
              {detail.outcome.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl border border-violet-500/35 bg-violet-500/10 p-3.5">
            <p className="flex items-center gap-1.5 font-semibold text-violet-300">
              <Cpu className="h-3.5 w-3.5" />
              Algorithm / Model Used
            </p>
            <ul className="mt-1.5 space-y-1 text-slate-100 list-disc pl-4">
              {detail.algorithm.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
        </div>

        <div className="mt-4 flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-cyan-500 px-4 py-1.5 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
