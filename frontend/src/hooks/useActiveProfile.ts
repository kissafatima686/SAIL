import { useEffect, useState } from 'react'

export interface StoredProfile {
  id: string
  fullName: string
  email: string
  role: string
  department: string
  avatarDataUrl: string | null
}

export const PROFILES_STORAGE_KEY = 'sail_profiles_v1'
export const ACTIVE_PROFILE_ID_KEY = 'sail_active_profile_id_v1'
export const PROFILE_UPDATED_EVENT = 'sail-profile-updated'

export const DEFAULT_PROFILE: StoredProfile = {
  id: 'prof-default',
  fullName: 'Human Supervisor',
  email: 'supervisor@sail.local',
  role: 'SOC Lead Analyst',
  department: 'Network Defense Lab',
  avatarDataUrl: null,
}

export function getProfileInitials(name: string): string {
  return (
    name
      .split(' ')
      .filter(Boolean)
      .map((p) => p[0]?.toUpperCase())
      .slice(0, 2)
      .join('') || 'HS'
  )
}

export function readActiveProfile(): StoredProfile {
  try {
    const raw = localStorage.getItem(PROFILES_STORAGE_KEY)
    const activeId = localStorage.getItem(ACTIVE_PROFILE_ID_KEY)
    if (raw) {
      const list = JSON.parse(raw)
      if (Array.isArray(list) && list.length > 0) {
        return (
          list.find((p: StoredProfile) => p.id === activeId) ??
          list[0] ??
          DEFAULT_PROFILE
        )
      }
    }
  } catch {
    // ignore storage errors
  }
  return DEFAULT_PROFILE
}

export function notifyProfileUpdated(): void {
  window.dispatchEvent(new Event(PROFILE_UPDATED_EVENT))
}

export function useActiveProfile(): StoredProfile {
  const [profile, setProfile] = useState<StoredProfile>(readActiveProfile)

  useEffect(() => {
    const sync = () => setProfile(readActiveProfile())
    window.addEventListener(PROFILE_UPDATED_EVENT, sync)
    window.addEventListener('storage', sync)
    return () => {
      window.removeEventListener(PROFILE_UPDATED_EVENT, sync)
      window.removeEventListener('storage', sync)
    }
  }, [])

  return profile
}
