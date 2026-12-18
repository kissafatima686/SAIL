import { CheckCircle2, KeyRound, Mail, Shield, User } from 'lucide-react'
import { useState, type FormEvent } from 'react'

interface ProfileState {
  fullName: string
  email: string
  role: string
  department: string
}

const STORAGE_KEY = 'sail_supervisor_profile'

function loadProfile(): ProfileState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) return JSON.parse(raw)
  } catch {
    // ignore storage errors
  }
  return {
    fullName: 'Human Supervisor',
    email: 'supervisor@sail.local',
    role: 'SOC Lead Analyst & ML Researcher',
    department: 'Cybersecurity Operations Lab',
  }
}

export function Profile() {
  const [profile, setProfile] = useState<ProfileState>(loadProfile)
  const [savedMsg, setSavedMsg] = useState<string | null>(null)

  const [currentPw, setCurrentPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confirmPw, setConfirmPw] = useState('')
  const [pwFeedback, setPwFeedback] = useState<{ ok: boolean; text: string } | null>(null)

  const handleSaveProfile = (e: FormEvent) => {
    e.preventDefault()
    if (!profile.fullName.trim() || !profile.email.includes('@')) {
      setSavedMsg('Please enter a valid full name and email address.')
      return
    }
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(profile))
    } catch {
      // ignore
    }
    setSavedMsg('Profile preferences saved locally.')
  }

  const handlePasswordUpdate = (e: FormEvent) => {
    e.preventDefault()
    if (!currentPw) {
      setPwFeedback({ ok: false, text: 'Enter your current password.' })
      return
    }
    if (newPw.length < 8) {
      setPwFeedback({ ok: false, text: 'New password must be at least 8 characters.' })
      return
    }
    if (newPw !== confirmPw) {
      setPwFeedback({ ok: false, text: 'New password and confirmation do not match.' })
      return
    }
    setCurrentPw('')
    setNewPw('')
    setConfirmPw('')
    setPwFeedback({
      ok: true,
      text: 'Password validation passed (local research prototype — no external auth server configured).',
    })
  }

  const initials = profile.fullName
    .split(' ')
    .filter(Boolean)
    .map((p) => p[0]?.toUpperCase())
    .slice(0, 2)
    .join('')

  return (
    <div className="space-y-6">
      {/* Identity Header */}
      <section className="sail-panel flex flex-wrap items-center gap-5 p-6">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl border border-cyan-500/40 bg-gradient-to-br from-cyan-500/25 to-violet-500/25 text-xl font-bold text-cyan-200 shadow-glow-cyan">
          {initials || 'HS'}
        </div>
        <div className="flex-1 min-w-[200px]">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-xl font-bold text-slate-100">{profile.fullName}</h2>
            <span className="rounded-full border border-emerald-500/35 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-emerald-300">
              ACTIVE SUPERVISOR
            </span>
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            {profile.role} · {profile.department}
          </p>
          <div className="mt-2 flex flex-wrap gap-4 font-mono text-[11px] text-slate-400">
            <span className="inline-flex items-center gap-1">
              <Mail className="h-3.5 w-3.5 text-cyan-400" />
              {profile.email}
            </span>
            <span className="inline-flex items-center gap-1">
              <Shield className="h-3.5 w-3.5 text-violet-400" />
              Approval Authority: Simulated Environment
            </span>
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Edit Profile Form */}
        <form onSubmit={handleSaveProfile} className="sail-panel p-5 space-y-4">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <User className="h-4 w-4 text-cyan-400" />
            Edit Profile Information
          </h3>

          <div className="space-y-3 text-xs">
            <label className="block">
              <span className="text-slate-400">Full Name</span>
              <input
                type="text"
                value={profile.fullName}
                onChange={(e) => setProfile({ ...profile, fullName: e.target.value })}
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-cyan-500/60 focus:outline-none"
              />
            </label>
            <label className="block">
              <span className="text-slate-400">Email Address</span>
              <input
                type="email"
                value={profile.email}
                onChange={(e) => setProfile({ ...profile, email: e.target.value })}
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-cyan-500/60 focus:outline-none"
              />
            </label>
            <label className="block">
              <span className="text-slate-400">Role Title</span>
              <input
                type="text"
                value={profile.role}
                onChange={(e) => setProfile({ ...profile, role: e.target.value })}
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-cyan-500/60 focus:outline-none"
              />
            </label>
            <label className="block">
              <span className="text-slate-400">Department / Lab</span>
              <input
                type="text"
                value={profile.department}
                onChange={(e) => setProfile({ ...profile, department: e.target.value })}
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-cyan-500/60 focus:outline-none"
              />
            </label>
          </div>

          {savedMsg && (
            <p className="flex items-center gap-1.5 text-xs text-emerald-300">
              <CheckCircle2 className="h-4 w-4" />
              {savedMsg}
            </p>
          )}

          <button
            type="submit"
            className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
          >
            Save Profile
          </button>
        </form>

        {/* Update Password Form */}
        <form onSubmit={handlePasswordUpdate} className="sail-panel p-5 space-y-4">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <KeyRound className="h-4 w-4 text-violet-400" />
            Security &amp; Password Update
          </h3>

          <div className="space-y-3 text-xs">
            <label className="block">
              <span className="text-slate-400">Current Password</span>
              <input
                type="password"
                value={currentPw}
                onChange={(e) => setCurrentPw(e.target.value)}
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-violet-500/60 focus:outline-none"
              />
            </label>
            <label className="block">
              <span className="text-slate-400">New Password (min 8 chars)</span>
              <input
                type="password"
                value={newPw}
                onChange={(e) => setNewPw(e.target.value)}
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-violet-500/60 focus:outline-none"
              />
            </label>
            <label className="block">
              <span className="text-slate-400">Confirm New Password</span>
              <input
                type="password"
                value={confirmPw}
                onChange={(e) => setConfirmPw(e.target.value)}
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-violet-500/60 focus:outline-none"
              />
            </label>
          </div>

          {pwFeedback && (
            <p
              className={`text-xs ${
                pwFeedback.ok ? 'text-emerald-300' : 'text-red-300'
              }`}
            >
              {pwFeedback.text}
            </p>
          )}

          <button
            type="submit"
            className="rounded-lg border border-violet-500/40 bg-violet-500/15 px-4 py-2 text-xs font-semibold text-violet-200 hover:bg-violet-500/25"
          >
            Validate &amp; Update Password
          </button>
        </form>
      </div>
    </div>
  )
}
