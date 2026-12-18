import {
  Camera,
  CheckCircle2,
  KeyRound,
  Pencil,
  Plus,
  Trash2,
  User,
  X,
} from 'lucide-react'
import { useRef, useState, type ChangeEvent, type FormEvent } from 'react'
import { notifyProfileUpdated } from '../hooks/useActiveProfile'

interface ProfileItem {
  id: string
  fullName: string
  email: string
  role: string
  department: string
  avatarDataUrl: string | null
}

const PROFILES_KEY = 'sail_profiles_v1'
const ACTIVE_ID_KEY = 'sail_active_profile_id_v1'

const DEFAULT_PROFILE: ProfileItem = {
  id: 'prof-default',
  fullName: 'Human Supervisor',
  email: 'supervisor@sail.local',
  role: 'SOC Lead Analyst',
  department: 'Network Defense Lab',
  avatarDataUrl: null,
}

function loadProfiles(): ProfileItem[] {
  try {
    const raw = localStorage.getItem(PROFILES_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed) && parsed.length > 0) return parsed
    }
  } catch {
    // ignore storage errors
  }
  return [DEFAULT_PROFILE]
}

function loadActiveId(list: ProfileItem[]): string {
  try {
    const saved = localStorage.getItem(ACTIVE_ID_KEY)
    if (saved && list.some((p) => p.id === saved)) return saved
  } catch {
    // ignore
  }
  return list[0].id
}

function getInitials(name: string): string {
  return (
    name
      .split(' ')
      .filter(Boolean)
      .map((p) => p[0]?.toUpperCase())
      .slice(0, 2)
      .join('') || 'HS'
  )
}

export function Profile() {
  const [profiles, setProfiles] = useState<ProfileItem[]>(loadProfiles)
  const [activeId, setActiveId] = useState<string>(() => loadActiveId(loadProfiles()))
  const [editingId, setEditingId] = useState<string | null>(activeId)
  const [isCreating, setIsCreating] = useState(false)

  const initialTarget =
    profiles.find((p) => p.id === activeId) ?? profiles[0] ?? DEFAULT_PROFILE

  const [form, setForm] = useState<Omit<ProfileItem, 'id'>>({
    fullName: initialTarget.fullName,
    email: initialTarget.email,
    role: initialTarget.role,
    department: initialTarget.department,
    avatarDataUrl: initialTarget.avatarDataUrl,
  })
  const [formMsg, setFormMsg] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const [currentPw, setCurrentPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confirmPw, setConfirmPw] = useState('')
  const [pwFeedback, setPwFeedback] = useState<{ ok: boolean; text: string } | null>(null)

  const persist = (nextList: ProfileItem[], nextActive: string) => {
    setProfiles(nextList)
    setActiveId(nextActive)
    try {
      localStorage.setItem(PROFILES_KEY, JSON.stringify(nextList))
      localStorage.setItem(ACTIVE_ID_KEY, nextActive)
    } catch {
      // ignore quota errors
    }
    notifyProfileUpdated()
  }

  const startCreate = () => {
    setIsCreating(true)
    setEditingId(null)
    setForm({
      fullName: '',
      email: '',
      role: '',
      department: '',
      avatarDataUrl: null,
    })
    setFormMsg(null)
  }

  const startEdit = (item: ProfileItem) => {
    setIsCreating(false)
    setEditingId(item.id)
    setForm({
      fullName: item.fullName,
      email: item.email,
      role: item.role,
      department: item.department,
      avatarDataUrl: item.avatarDataUrl,
    })
    setFormMsg(null)
  }

  const handlePhotoUpload = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (!file.type.startsWith('image/')) {
      setFormMsg('Please select an image file.')
      return
    }
    const reader = new FileReader()
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setForm((prev) => ({ ...prev, avatarDataUrl: reader.result as string }))
        setFormMsg(null)
      }
    }
    reader.readAsDataURL(file)
    e.target.value = ''
  }

  const handleSave = (e: FormEvent) => {
    e.preventDefault()
    if (!form.fullName.trim() || !form.email.includes('@')) {
      setFormMsg('Enter a valid name and email.')
      return
    }

    if (isCreating) {
      const created: ProfileItem = {
        id: `prof-${Date.now()}`,
        fullName: form.fullName.trim(),
        email: form.email.trim(),
        role: form.role.trim() || 'Analyst',
        department: form.department.trim() || 'SAIL Lab',
        avatarDataUrl: form.avatarDataUrl,
      }
      const nextList = [...profiles, created]
      persist(nextList, created.id)
      setIsCreating(false)
      setEditingId(created.id)
      setFormMsg('Profile created.')
      return
    }

    if (editingId) {
      const nextList = profiles.map((p) =>
        p.id === editingId
          ? {
              ...p,
              fullName: form.fullName.trim(),
              email: form.email.trim(),
              role: form.role.trim(),
              department: form.department.trim(),
              avatarDataUrl: form.avatarDataUrl,
            }
          : p,
      )
      persist(nextList, activeId)
      setFormMsg('Profile updated.')
    }
  }

  const handleDelete = (id: string) => {
    if (profiles.length <= 1) {
      setFormMsg('At least one profile must remain.')
      return
    }
    const nextList = profiles.filter((p) => p.id !== id)
    const nextActive = activeId === id ? nextList[0].id : activeId
    persist(nextList, nextActive)
    if (editingId === id) {
      const fallback = nextList.find((p) => p.id === nextActive) ?? nextList[0]
      startEdit(fallback)
    }
    setFormMsg('Profile deleted.')
  }

  const handlePasswordUpdate = (e: FormEvent) => {
    e.preventDefault()
    if (!currentPw) {
      setPwFeedback({ ok: false, text: 'Enter current password.' })
      return
    }
    if (newPw.length < 8) {
      setPwFeedback({ ok: false, text: 'Minimum 8 characters required.' })
      return
    }
    if (newPw !== confirmPw) {
      setPwFeedback({ ok: false, text: 'Passwords do not match.' })
      return
    }
    setCurrentPw('')
    setNewPw('')
    setConfirmPw('')
    setPwFeedback({ ok: true, text: 'Password updated.' })
  }

  return (
    <div className="space-y-6">
      {/* Saved Profiles (CRUD List) */}
      <section className="sail-panel p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <User className="h-4 w-4 text-cyan-400" />
            Profiles ({profiles.length})
          </h3>
          <button
            type="button"
            onClick={startCreate}
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Profile
          </button>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {profiles.map((item) => {
            const isActive = item.id === activeId
            const isEditing = !isCreating && item.id === editingId
            return (
              <div
                key={item.id}
                className={`flex items-center justify-between gap-3 rounded-xl border p-3.5 transition-colors ${
                  isEditing
                    ? 'border-cyan-400/70 bg-cyan-500/10'
                    : 'border-sail-border bg-sail-bg/70 hover:border-slate-600'
                }`}
              >
                <div className="flex items-center gap-3 min-w-0">
                  {item.avatarDataUrl ? (
                    <img
                      src={item.avatarDataUrl}
                      alt={item.fullName}
                      className="h-11 w-11 shrink-0 rounded-xl border border-cyan-500/40 object-cover"
                    />
                  ) : (
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-cyan-500/35 bg-cyan-500/15 font-mono text-sm font-bold text-cyan-200">
                      {getInitials(item.fullName)}
                    </div>
                  )}
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <p className="truncate text-xs font-semibold text-slate-100">
                        {item.fullName}
                      </p>
                      {isActive && (
                        <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase text-emerald-300">
                          Active
                        </span>
                      )}
                    </div>
                    <p className="truncate text-[11px] text-slate-400">{item.role}</p>
                    <p className="truncate font-mono text-[10px] text-slate-500">
                      {item.email}
                    </p>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-1">
                  {!isActive && (
                    <button
                      type="button"
                      onClick={() => persist(profiles, item.id)}
                      className="rounded-md border border-emerald-500/35 bg-emerald-500/10 px-2 py-1 text-[10px] font-medium text-emerald-300 hover:bg-emerald-500/20"
                    >
                      Use
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => startEdit(item)}
                    title="Edit profile"
                    className="rounded-md p-1.5 text-slate-400 hover:bg-sail-panel hover:text-cyan-300"
                  >
                    <Pencil className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(item.id)}
                    disabled={profiles.length <= 1}
                    title="Delete profile"
                    className="rounded-md p-1.5 text-slate-400 hover:bg-red-500/15 hover:text-red-300 disabled:opacity-30"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Create / Update Profile Form + Photo Upload */}
        <form onSubmit={handleSave} className="sail-panel p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <User className="h-4 w-4 text-cyan-400" />
              {isCreating ? 'Create New Profile' : 'Edit Profile'}
            </h3>
            {isCreating && (
              <button
                type="button"
                onClick={() => {
                  const current =
                    profiles.find((p) => p.id === activeId) ?? profiles[0]
                  startEdit(current)
                }}
                className="inline-flex items-center gap-1 text-xs text-slate-400 hover:text-slate-200"
              >
                <X className="h-3.5 w-3.5" />
                Cancel
              </button>
            )}
          </div>

          {/* Photo Upload Row */}
          <div className="flex items-center gap-4">
            {form.avatarDataUrl ? (
              <img
                src={form.avatarDataUrl}
                alt="Profile preview"
                className="h-16 w-16 rounded-2xl border border-cyan-500/40 object-cover"
              />
            ) : (
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl border border-cyan-500/35 bg-cyan-500/15 font-mono text-lg font-bold text-cyan-200">
                {getInitials(form.fullName)}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handlePhotoUpload}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/25"
              >
                <Camera className="h-3.5 w-3.5" />
                Upload Photo
              </button>
              {form.avatarDataUrl && (
                <button
                  type="button"
                  onClick={() => setForm((prev) => ({ ...prev, avatarDataUrl: null }))}
                  className="rounded-lg border border-red-500/35 bg-red-500/10 px-2.5 py-1.5 text-xs text-red-300 hover:bg-red-500/20"
                >
                  Remove
                </button>
              )}
            </div>
          </div>

          <div className="space-y-3 text-xs">
            <label className="block">
              <span className="text-slate-400">Full Name</span>
              <input
                type="text"
                value={form.fullName}
                onChange={(e) => setForm({ ...form, fullName: e.target.value })}
                placeholder="Enter full name"
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-cyan-500/60 focus:outline-none"
              />
            </label>
            <label className="block">
              <span className="text-slate-400">Email</span>
              <input
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="name@sail.local"
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-cyan-500/60 focus:outline-none"
              />
            </label>
            <label className="block">
              <span className="text-slate-400">Role</span>
              <input
                type="text"
                value={form.role}
                onChange={(e) => setForm({ ...form, role: e.target.value })}
                placeholder="SOC Lead Analyst"
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-cyan-500/60 focus:outline-none"
              />
            </label>
            <label className="block">
              <span className="text-slate-400">Department</span>
              <input
                type="text"
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                placeholder="Network Defense Lab"
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-cyan-500/60 focus:outline-none"
              />
            </label>
          </div>

          {formMsg && (
            <p className="flex items-center gap-1.5 text-xs text-emerald-300">
              <CheckCircle2 className="h-4 w-4" />
              {formMsg}
            </p>
          )}

          <button
            type="submit"
            className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
          >
            {isCreating ? 'Create Profile' : 'Save Changes'}
          </button>
        </form>

        {/* Update Password Form */}
        <form onSubmit={handlePasswordUpdate} className="sail-panel p-5 space-y-4">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <KeyRound className="h-4 w-4 text-violet-400" />
            Password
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
              <span className="text-slate-400">New Password</span>
              <input
                type="password"
                value={newPw}
                onChange={(e) => setNewPw(e.target.value)}
                className="mt-1 w-full rounded-lg border border-sail-border bg-sail-bg px-3 py-2 text-slate-100 focus:border-violet-500/60 focus:outline-none"
              />
            </label>
            <label className="block">
              <span className="text-slate-400">Confirm Password</span>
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
            Update Password
          </button>
        </form>
      </div>
    </div>
  )
}
