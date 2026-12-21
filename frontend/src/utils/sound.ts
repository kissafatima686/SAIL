/**
 * Lightweight Web Audio API synthesizer for SAIL agent communication beeps.
 * Zero external audio files; gracefully ignores browser autoplay blocks.
 */

let sharedCtx: AudioContext | null = null

function getAudioContext(): AudioContext | null {
  if (typeof window === 'undefined') return null
  const AudioCtx =
    window.AudioContext ||
    (window as unknown as { webkitAudioContext?: typeof AudioContext })
      .webkitAudioContext
  if (!AudioCtx) return null
  if (!sharedCtx) {
    sharedCtx = new AudioCtx()
  }
  if (sharedCtx.state === 'suspended') {
    void sharedCtx.resume().catch(() => {})
  }
  return sharedCtx
}

export type BeepKind = 'sendA' | 'sendB' | 'confirm' | 'decoded' | 'intro' | 'alarm' | 'resolved'

export function playAgentBeep(kind: BeepKind, enabled = true): void {
  if (!enabled) return
  try {
    const ctx = getAudioContext()
    if (!ctx) return

    const now = ctx.currentTime
    const playTone = (
      freq: number,
      startOffset: number,
      duration: number,
      volume = 0.08,
      type: OscillatorType = 'sine',
    ) => {
      const osc = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.type = type
      osc.frequency.setValueAtTime(freq, now + startOffset)
      gain.gain.setValueAtTime(0.0001, now + startOffset)
      gain.gain.exponentialRampToValueAtTime(volume, now + startOffset + 0.015)
      gain.gain.exponentialRampToValueAtTime(
        0.0001,
        now + startOffset + duration,
      )
      osc.connect(gain)
      gain.connect(ctx.destination)
      osc.start(now + startOffset)
      osc.stop(now + startOffset + duration + 0.02)
    }

    if (kind === 'sendA') {
      // Crisp high-tech two-tone dispatch beep (Oona -> Doss)
      playTone(680, 0, 0.08, 0.075, 'triangle')
      playTone(920, 0.085, 0.1, 0.075, 'sine')
    } else if (kind === 'sendB') {
      // Distinct reply beep (Doss -> Oona)
      playTone(540, 0, 0.08, 0.075, 'triangle')
      playTone(440, 0.085, 0.1, 0.075, 'sine')
    } else if (kind === 'confirm') {
      // Confirmation chirp (Round 3)
      playTone(760, 0, 0.07, 0.07, 'sine')
      playTone(1040, 0.075, 0.11, 0.08, 'sine')
    } else if (kind === 'decoded') {
      // Soft completion chime when Precautions bubble opens
      playTone(587.33, 0, 0.09, 0.06, 'sine')
      playTone(880, 0.095, 0.16, 0.065, 'sine')
    } else if (kind === 'intro') {
      // Gentle greeting pop
      playTone(620, 0, 0.06, 0.045, 'sine')
    } else if (kind === 'alarm') {
      // Loud, rapid high-urgency red-alert siren when USB threat is detected
      playTone(1040, 0.0, 0.12, 0.28, 'square')
      playTone(740, 0.13, 0.12, 0.26, 'sawtooth')
      playTone(1180, 0.26, 0.12, 0.28, 'square')
      playTone(740, 0.39, 0.12, 0.26, 'sawtooth')
      playTone(1240, 0.52, 0.16, 0.3, 'square')
    } else if (kind === 'resolved') {
      // Clean resolution chime when Theros quarantines USB threats
      playTone(523.25, 0, 0.09, 0.07, 'sine')
      playTone(659.25, 0.09, 0.09, 0.07, 'sine')
      playTone(783.99, 0.18, 0.18, 0.08, 'sine')
    }
  } catch {
    // Ignore audio errors if blocked by browser policy
  }
}
