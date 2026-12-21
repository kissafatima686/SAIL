import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { CheckCircle2, RotateCcw, Sparkles, Volume2, VolumeX } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { AnalyzeResponse, PrecautionItem } from '../../services/api'
import { playAgentBeep } from '../../utils/sound'
import { RobotAgentAvatar } from './RobotAgentAvatar'

interface IntroStep {
  speaker: 'oona' | 'dos' | 'theros'
  wave?: boolean
  title: string
  text: string
  bg: string
  border: string
}

const INTRO_SCRIPT: IntroStep[] = [
  {
    speaker: 'oona',
    wave: true,
    title: 'Oona · Threat Detector',
    text: "Hey! I'm Oona. Welcome to SAIL!",
    bg: '#0e7490',
    border: '#155e75',
  },
  {
    speaker: 'dos',
    wave: true,
    title: 'Dos · Defense Analyst',
    text: "Hey! I'm Dos. Nice to meet you!",
    bg: '#5b21b6',
    border: '#4c1d95',
  },
  {
    speaker: 'theros',
    wave: true,
    title: 'Theros · USB Sentinel',
    text: "Hey! I'm Theros. I guard your USB ports and resolve USB attacks!",
    bg: '#047857',
    border: '#065f46',
  },
  {
    speaker: 'oona',
    title: 'Our Speciality',
    text: 'We talk in our own learned 4-digit secret language (just 2 bytes!) for ultra-fast, secure communication.',
    bg: '#0f766e',
    border: '#115e59',
  },
  {
    speaker: 'oona',
    title: 'Oona — How My Slots Work',
    text: 'I compress every incident into 4 digits (0–15). Slots 1–2 capture threat & complexity level, while Slots 3–4 encode host & traffic context.',
    bg: '#92400e',
    border: '#78350f',
  },
  {
    speaker: 'dos',
    title: 'Dos — How I Decode',
    text: "I never see raw data — I decode Oona's 4 digits into Threat, Risk, Device, and Precautions, then coordinate with Theros to resolve USB threats!",
    bg: '#3730a3',
    border: '#312e81',
  },
]

interface AgentChannelVisualizerProps {
  session: AnalyzeResponse | null
  /** 0 = idle, 1..7 = active timeline stage */
  stage: number
  paused: boolean
  /** True when Theros detects an active USB threat — turns all 3 robots RED + vibrate */
  usbAlarm?: boolean
  /** Number of active USB threats */
  usbThreatCount?: number
}

const RISK_TEXT_COLOR: Record<string, string> = {
  low: 'text-emerald-400',
  medium: 'text-amber-400',
  high: 'text-orange-400',
  critical: 'text-red-400',
}

const THREAT_PRECAUTIONS: Record<string, string[]> = {
  login_anomaly: [
    'Rate-limit or temporarily lock repeated failed login attempts.',
    'Reset targeted passwords and enable MFA immediately.',
    'Audit auth logs to identify the brute-force source.',
  ],
  unusual_traffic: [
    'Apply rate-limiting and filter abnormal traffic sources.',
    'Inspect host services for floods or request loops.',
    'Isolate the simulated host if traffic spikes persist.',
  ],
  unusual_data_transfer: [
    'Verify whether the large outbound transfer was authorized.',
    'Restrict external egress permissions until reviewed.',
    'Audit recently accessed files for potential data leaks.',
  ],
  suspicious_access: [
    'Revoke unauthorized privileges to restricted resources.',
    'Verify off-hours access against approved schedules.',
    'Flag the host and monitor resource access closely.',
  ],
  suspicious_connection: [
    'Terminate unrecognized outbound/inbound connections.',
    'Check neighboring hosts for lateral movement patterns.',
    'Increase network telemetry monitoring on this host.',
  ],
  normal: [
    'Telemetry looks normal — no isolation required.',
    'Continue standard passive monitoring and logging.',
  ],
}

export function AgentChannelVisualizer({
  session,
  stage,
  paused,
  usbAlarm = false,
  usbThreatCount = 0,
}: AgentChannelVisualizerProps) {
  const reducedMotion = useReducedMotion()

  const transmitting = stage === 4 && !paused
  const decodedVisible = stage >= 6 && session !== null

  const [soundEnabled, setSoundEnabled] = useState(true)
  // Intro dialogue index: 0..INTRO_SCRIPT.length-1 while playing, -1 when finished/skipped
  const [introIndex, setIntroIndex] = useState<number>(0)

  // Auto-advance the greeting & slot explanation intro when idle (stage === 0)
  useEffect(() => {
    if (stage > 0) {
      setIntroIndex(-1)
      return
    }
    if (introIndex < 0) return
    playAgentBeep('intro', soundEnabled)
    const duration = introIndex <= 1 ? 3000 : 4600
    const id = window.setTimeout(() => {
      setIntroIndex((prev) => (prev + 1 < INTRO_SCRIPT.length ? prev + 1 : -1))
    }, duration)
    return () => window.clearTimeout(id)
  }, [introIndex, stage, soundEnabled])

  const activeIntro = stage === 0 && introIndex >= 0 ? INTRO_SCRIPT[introIndex] : null

  // 3-round back-and-forth symbolic discussion during stage 4 + beep sounds:
  // Round 1: Oona -> Doss | Round 2: Doss -> Oona | Round 3: Oona -> Doss
  const [discussionRound, setDiscussionRound] = useState<1 | 2 | 3>(1)

  useEffect(() => {
    if (!transmitting) {
      setDiscussionRound(1)
      return
    }
    setDiscussionRound(1)
    playAgentBeep('sendA', soundEnabled)
    const t2 = window.setTimeout(() => {
      setDiscussionRound(2)
      playAgentBeep('sendB', soundEnabled)
    }, 950)
    const t3 = window.setTimeout(() => {
      setDiscussionRound(3)
      playAgentBeep('confirm', soundEnabled)
    }, 1900)
    return () => {
      window.clearTimeout(t2)
      window.clearTimeout(t3)
    }
  }, [transmitting, session?.message_id, soundEnabled])

  // Soft chime when Doss opens the Precautions bubble
  useEffect(() => {
    if (stage === 6 && session) {
      playAgentBeep('decoded', soundEnabled)
    }
  }, [stage, session?.message_id, soundEnabled])

  // Play loud, rapid repeating alarm siren while USB threat alarm is active
  useEffect(() => {
    if (!usbAlarm) return
    setIntroIndex(-1)
    if (!soundEnabled) return
    playAgentBeep('alarm', true)
    const id = window.setInterval(() => {
      playAgentBeep('alarm', true)
    }, 1100)
    return () => window.clearInterval(id)
  }, [usbAlarm, usbThreatCount, soundEnabled])

  const agentAActive =
    usbAlarm ||
    activeIntro?.speaker === 'oona' ||
    (!paused &&
      ((stage >= 2 && stage <= 3) || (stage === 4 && discussionRound !== 2)))
  const agentBActive =
    usbAlarm ||
    activeIntro?.speaker === 'dos' ||
    (!paused &&
      ((stage === 4 && discussionRound === 2) || (stage >= 5 && stage <= 7)))
  const therosActive =
    usbAlarm ||
    activeIntro?.speaker === 'theros' ||
    (!paused && usbAlarm && stage >= 4)
  const oonaWaving = Boolean(activeIntro?.speaker === 'oona' && activeIntro.wave)
  const dosWaving = Boolean(activeIntro?.speaker === 'dos' && activeIntro.wave)
  const therosWaving = Boolean(activeIntro?.speaker === 'theros' && activeIntro.wave)

  const [bubbleDismissed, setBubbleDismissed] = useState(false)
  const bubbleRef = useRef<HTMLDivElement | null>(null)

  // Reset dismissed state whenever a new session runs
  useEffect(() => {
    setBubbleDismissed(false)
  }, [session?.message_id, stage < 6])

  const displayedPrecautions: PrecautionItem[] =
    session?.precautions ??
    (
      THREAT_PRECAUTIONS[session?.decoded_prediction.predicted_threat ?? 'unusual_traffic'] ??
      THREAT_PRECAUTIONS.unusual_traffic
    ).map((text) => ({ text, learned: false, times_confirmed: 0 }))

  const showBubble = decodedVisible && !bubbleDismissed
  const isUsbSession = Boolean(
    usbAlarm || session?.incident_text?.trim().startsWith('USB '),
  )

  // Close speech bubble when clicking anywhere outside it
  useEffect(() => {
    if (!showBubble) return
    const handleOutsideClick = (e: MouseEvent) => {
      if (bubbleRef.current && !bubbleRef.current.contains(e.target as Node)) {
        setBubbleDismissed(true)
      }
    }
    document.addEventListener('mousedown', handleOutsideClick)
    return () => document.removeEventListener('mousedown', handleOutsideClick)
  }, [showBubble])

  const agentAStatus =
    stage === 0
      ? 'Standby'
      : stage === 1
        ? 'Receiving Event'
        : stage === 2
          ? 'Extracting Features'
          : stage === 3
            ? 'Generating Symbols'
            : stage === 4
              ? 'Transmitting Signal'
              : 'Signal Dispatched'

  const agentBStatus =
    stage < 4
      ? 'Listening on Channel'
      : stage === 4
        ? 'Receiving Symbols'
        : stage === 5
          ? 'Decoding Neural Signal'
          : stage === 6
            ? 'Assessing Threat'
            : 'Recommendation Ready'

  return (
    <div className="space-y-6">
      {/* ==================== TOP SECTION: OONA + DOS + THEROS ROBOTS & METEOROID CHANNEL ==================== */}
      <section
        aria-label="Three-Agent Emergent Symbolic Communication"
        className={`sail-panel relative overflow-visible p-5 sm:p-6 min-h-[260px] transition-colors ${
          usbAlarm ? 'border-red-500/85 bg-red-950/25 shadow-[0_0_32px_rgba(239,68,68,0.28)]' : ''
        }`}
      >
        <div className="pointer-events-none absolute inset-0 overflow-hidden rounded-xl">
          <div
            className={`absolute -left-24 top-1/2 h-64 w-64 -translate-y-1/2 rounded-full blur-3xl ${
              usbAlarm ? 'bg-red-500/25' : 'bg-cyan-500/10'
            }`}
          />
          <div
            className={`absolute -right-24 top-1/2 h-64 w-64 -translate-y-1/2 rounded-full blur-3xl ${
              usbAlarm ? 'bg-red-500/25' : 'bg-emerald-500/10'
            }`}
          />
        </div>

        {/* Top-Right Controls: Replay Intro & Sound Toggle */}
        <div className="relative z-20 mb-2 flex items-center justify-end gap-2">
          {stage === 0 && (
            <button
              type="button"
              onClick={() =>
                setIntroIndex((prev) => (prev >= 0 ? -1 : 0))
              }
              className="inline-flex items-center gap-1 rounded-md border border-sail-border bg-sail-bg/80 px-2 py-1 text-[10px] font-medium text-slate-300 hover:border-cyan-500/50 hover:text-cyan-200"
            >
              <RotateCcw className="h-3 w-3" />
              {activeIntro ? 'Skip Intro' : 'Replay Intro'}
            </button>
          )}
          <button
            type="button"
            onClick={() => setSoundEnabled((s) => !s)}
            title={soundEnabled ? 'Mute agent beeps' : 'Unmute agent beeps'}
            className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-[10px] font-medium transition-colors ${
              soundEnabled
                ? 'border-amber-500/40 bg-amber-500/10 text-amber-300'
                : 'border-sail-border bg-sail-bg/80 text-slate-400'
            }`}
          >
            {soundEnabled ? <Volume2 className="h-3 w-3" /> : <VolumeX className="h-3 w-3" />}
            {soundEnabled ? 'Sound On' : 'Muted'}
          </button>
        </div>

        <div className="relative grid gap-4 lg:grid-cols-[0.8fr_0.9fr_0.8fr_0.9fr_0.8fr] items-center">
          {/* 1. OONA (THREAT DETECTOR) */}
          <div className="relative flex flex-col items-center">
            <AnimatePresence>
              {activeIntro?.speaker === 'oona' && (
                <motion.div
                  key={`intro-oona-${introIndex}`}
                  initial={reducedMotion ? false : { opacity: 0, scale: 0.92, y: 8 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  exit={reducedMotion ? { opacity: 0 } : { opacity: 0, scale: 0.94, y: 4 }}
                  transition={{ duration: 0.25 }}
                  onClick={() =>
                    setIntroIndex((prev) =>
                      prev + 1 < INTRO_SCRIPT.length ? prev + 1 : -1,
                    )
                  }
                  className="relative z-30 mb-3 w-full max-w-[270px] cursor-pointer lg:absolute lg:left-[calc(100%-8px)] lg:-top-10 lg:mb-0 lg:w-[255px]"
                >
                  <div
                    className="relative rounded-2xl rounded-bl-sm border-2 p-3 shadow-md"
                    style={{
                      backgroundColor: activeIntro.bg,
                      borderColor: activeIntro.border,
                    }}
                  >
                    <div
                      aria-hidden="true"
                      className="hidden lg:block absolute -left-[8px] bottom-3 h-3.5 w-3.5 rotate-45 border-l-2 border-b-2"
                      style={{
                        backgroundColor: activeIntro.bg,
                        borderColor: activeIntro.border,
                      }}
                    />
                    <p className="text-[10px] font-bold uppercase tracking-wider text-white/80">
                      {activeIntro.title}
                    </p>
                    <p className="mt-1 text-[11.5px] leading-snug text-white">
                      {activeIntro.text}
                    </p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            <RobotAgentAvatar
              accent="cyan"
              speaking={agentAActive}
              waving={oonaWaving}
              alarm={usbAlarm}
              label="Oona"
            />
            <h3 className="mt-1 text-sm font-bold text-slate-100">
              Oona — Threat Detector
            </h3>
            <span
              className={`mt-1 rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                usbAlarm
                  ? 'border-red-500 bg-red-500/20 text-red-300'
                  : 'border-cyan-500/35 bg-cyan-500/10 text-cyan-300'
              }`}
            >
              {usbAlarm
                ? 'USB ALARM'
                : paused
                  ? 'PAUSED'
                  : activeIntro?.speaker === 'oona'
                    ? 'SPEAKING'
                    : agentAStatus.toUpperCase()}
            </span>
          </div>

          {/* CHANNEL 1: OONA <-> DOS */}
          <div className="flex flex-col items-center justify-center py-2">
            <div className="relative flex h-12 w-full items-center">
              <div
                className="h-[2px] w-full rounded-full"
                style={{
                  background: usbAlarm
                    ? 'linear-gradient(90deg, #ef4444 0%, #f97316 50%, #ef4444 100%)'
                    : 'linear-gradient(90deg, #fde047 0%, #f59e0b 50%, #f97316 100%)',
                  boxShadow:
                    transmitting || usbAlarm
                      ? '0 0 10px rgba(249, 115, 22, 0.9), 0 0 20px rgba(250, 204, 21, 0.55)'
                      : '0 0 6px rgba(245, 158, 11, 0.5)',
                }}
              />

              {(transmitting || usbAlarm) && !reducedMotion && (
                <motion.div
                  key={`round-c1-${discussionRound}-${usbAlarm ? 'a' : 'n'}`}
                  className={`pointer-events-none absolute top-1/2 -translate-y-1/2 flex items-center ${
                    discussionRound === 2 && !usbAlarm ? 'flex-row-reverse' : ''
                  }`}
                  initial={{ left: discussionRound === 2 && !usbAlarm ? '94%' : '0%', opacity: 0 }}
                  animate={{
                    left: discussionRound === 2 && !usbAlarm ? ['94%', '0%'] : ['0%', '94%'],
                    opacity: [0, 1, 1, 1, 0],
                  }}
                  transition={{
                    duration: 0.9,
                    repeat: usbAlarm ? Infinity : 0,
                    ease: 'easeInOut',
                  }}
                >
                  <div
                    className={`${discussionRound === 2 && !usbAlarm ? '-ml-1' : '-mr-1'} h-[2.5px] w-12 rounded-full`}
                    style={{
                      background:
                        discussionRound === 2 && !usbAlarm
                          ? 'linear-gradient(270deg, rgba(249,115,22,0) 0%, rgba(249,115,22,0.85) 60%, rgba(254,249,195,1) 100%)'
                          : 'linear-gradient(90deg, rgba(249,115,22,0) 0%, rgba(249,115,22,0.85) 60%, rgba(254,249,195,1) 100%)',
                      filter: 'blur(0.4px)',
                    }}
                  />
                  <div className="relative flex items-center justify-center">
                    <span
                      className="absolute h-[1.5px] w-6 rounded-full bg-gradient-to-r from-transparent via-yellow-100 to-transparent"
                      style={{ filter: 'drop-shadow(0 0 4px #fde047)' }}
                    />
                    <span
                      className="absolute h-6 w-[1.5px] rounded-full bg-gradient-to-b from-transparent via-yellow-100 to-transparent"
                      style={{ filter: 'drop-shadow(0 0 4px #fde047)' }}
                    />
                    <div
                      className="h-2.5 w-2.5 rounded-full bg-white"
                      style={{
                        boxShadow:
                          '0 0 6px 2px #ffffff, 0 0 14px 5px #fde047, 0 0 26px 8px #f97316',
                      }}
                    />
                  </div>
                </motion.div>
              )}
            </div>
          </div>

          {/* 2. DOS (DEFENSE ANALYST) + INTRO BUBBLE + RED PRECAUTIONS BUBBLE */}
          <div className="relative flex flex-col items-center">
            <AnimatePresence>
              {activeIntro?.speaker === 'dos' && (
                <motion.div
                  key={`intro-dos-${introIndex}`}
                  initial={reducedMotion ? false : { opacity: 0, scale: 0.92, y: 8 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  exit={reducedMotion ? { opacity: 0 } : { opacity: 0, scale: 0.94, y: 4 }}
                  transition={{ duration: 0.25 }}
                  onClick={() =>
                    setIntroIndex((prev) =>
                      prev + 1 < INTRO_SCRIPT.length ? prev + 1 : -1,
                    )
                  }
                  className="relative z-30 mb-3 w-full max-w-[270px] cursor-pointer lg:absolute lg:right-[calc(100%-8px)] lg:-top-10 lg:mb-0 lg:w-[255px]"
                >
                  <div
                    className="relative rounded-2xl rounded-br-sm border-2 p-3 shadow-md"
                    style={{
                      backgroundColor: activeIntro.bg,
                      borderColor: activeIntro.border,
                    }}
                  >
                    <div
                      aria-hidden="true"
                      className="hidden lg:block absolute -right-[8px] bottom-3 h-3.5 w-3.5 rotate-45 border-r-2 border-t-2"
                      style={{
                        backgroundColor: activeIntro.bg,
                        borderColor: activeIntro.border,
                      }}
                    />
                    <p className="text-[10px] font-bold uppercase tracking-wider text-white/80">
                      {activeIntro.title}
                    </p>
                    <p className="mt-1 text-[11.5px] leading-snug text-white">
                      {activeIntro.text}
                    </p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            <AnimatePresence>
              {showBubble && session && !isUsbSession && (
                <motion.div
                  ref={bubbleRef}
                  key={session.message_id}
                  initial={reducedMotion ? false : { opacity: 0, scale: 0.92, y: 8 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  exit={reducedMotion ? { opacity: 0 } : { opacity: 0, scale: 0.94, y: 4 }}
                  transition={{ duration: 0.22 }}
                  className="relative z-30 mb-3 w-full max-w-[295px] lg:absolute lg:right-[calc(100%-10px)] lg:-top-16 lg:mb-0 lg:w-[275px]"
                >
                  <div className="relative rounded-2xl rounded-br-sm border-2 border-[#7f1d1d] bg-[#991b1b] p-3 shadow-md">
                    <div
                      aria-hidden="true"
                      className="hidden lg:block absolute -right-[8px] bottom-3 h-3.5 w-3.5 rotate-45 border-r-2 border-t-2 border-[#7f1d1d] bg-[#991b1b]"
                    />
                    <div
                      aria-hidden="true"
                      className="lg:hidden absolute -bottom-[8px] left-1/2 -translate-x-1/2 h-3.5 w-3.5 rotate-45 border-b-2 border-r-2 border-[#7f1d1d] bg-[#991b1b]"
                    />

                    <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-red-100">
                      Precautions
                    </p>
                    <ul className="space-y-1.5 text-[11px] leading-snug text-white">
                      {displayedPrecautions.map((item) => (
                        <li key={item.text} className="flex items-start gap-1.5">
                          {item.learned ? (
                            <Sparkles className="mt-0.5 h-3 w-3 shrink-0 text-amber-200" />
                          ) : (
                            <CheckCircle2 className="mt-0.5 h-3 w-3 shrink-0 text-red-200" />
                          )}
                          <span>{item.text}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            <button
              type="button"
              onClick={() => {
                if (decodedVisible && !isUsbSession) setBubbleDismissed(false)
              }}
              title={decodedVisible && !isUsbSession ? 'Click to view Dos precautions' : undefined}
              className={decodedVisible && !isUsbSession ? 'cursor-pointer focus:outline-none' : 'cursor-default focus:outline-none'}
            >
              <RobotAgentAvatar
                accent="violet"
                speaking={agentBActive}
                waving={dosWaving}
                alarm={usbAlarm}
                label="Dos"
              />
            </button>
            <h3 className="mt-1 text-sm font-bold text-slate-100">
              Dos — Defense Analyst
            </h3>
            <span
              className={`mt-1 rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                usbAlarm
                  ? 'border-red-500 bg-red-500/20 text-red-300'
                  : 'border-violet-500/35 bg-violet-500/10 text-violet-300'
              }`}
            >
              {usbAlarm
                ? 'COORDINATING'
                : paused
                  ? 'PAUSED'
                  : activeIntro?.speaker === 'dos'
                    ? 'SPEAKING'
                    : agentBStatus.toUpperCase()}
            </span>
          </div>

          {/* CHANNEL 2: DOS <-> THEROS */}
          <div className="flex flex-col items-center justify-center py-2">
            <div className="relative flex h-12 w-full items-center">
              <div
                className="h-[2px] w-full rounded-full"
                style={{
                  background: usbAlarm
                    ? 'linear-gradient(90deg, #f97316 0%, #ef4444 50%, #dc2626 100%)'
                    : 'linear-gradient(90deg, #f59e0b 0%, #f97316 50%, #34d399 100%)',
                  boxShadow: usbAlarm
                    ? '0 0 10px rgba(239, 68, 68, 0.9), 0 0 20px rgba(249, 115, 22, 0.55)'
                    : '0 0 6px rgba(245, 158, 11, 0.4)',
                }}
              />

              {usbAlarm && !reducedMotion && (
                <motion.div
                  className="pointer-events-none absolute top-1/2 -translate-y-1/2 flex items-center"
                  initial={{ left: '0%', opacity: 0 }}
                  animate={{ left: ['0%', '94%'], opacity: [0, 1, 1, 1, 0] }}
                  transition={{
                    duration: 0.85,
                    delay: 0.3,
                    repeat: Infinity,
                    ease: 'easeInOut',
                  }}
                >
                  <div
                    className="-mr-1 h-[2.5px] w-12 rounded-full"
                    style={{
                      background:
                        'linear-gradient(90deg, rgba(239,68,68,0) 0%, rgba(239,68,68,0.9) 60%, rgba(254,249,195,1) 100%)',
                    }}
                  />
                  <div
                    className="h-2.5 w-2.5 rounded-full bg-white"
                    style={{
                      boxShadow:
                        '0 0 6px 2px #ffffff, 0 0 14px 5px #fde047, 0 0 24px 8px #ef4444',
                    }}
                  />
                </motion.div>
              )}
            </div>
          </div>

          {/* 3. THEROS (USB SENTINEL & RESOLVER) */}
          <div className="relative flex flex-col items-center">
            <AnimatePresence>
              {activeIntro?.speaker === 'theros' && (
                <motion.div
                  key={`intro-theros-${introIndex}`}
                  initial={reducedMotion ? false : { opacity: 0, scale: 0.92, y: 8 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  exit={reducedMotion ? { opacity: 0 } : { opacity: 0, scale: 0.94, y: 4 }}
                  transition={{ duration: 0.25 }}
                  onClick={() =>
                    setIntroIndex((prev) =>
                      prev + 1 < INTRO_SCRIPT.length ? prev + 1 : -1,
                    )
                  }
                  className="relative z-30 mb-3 w-full max-w-[270px] cursor-pointer lg:absolute lg:right-[calc(100%-8px)] lg:-top-10 lg:mb-0 lg:w-[255px]"
                >
                  <div
                    className="relative rounded-2xl rounded-br-sm border-2 p-3 shadow-md"
                    style={{
                      backgroundColor: activeIntro.bg,
                      borderColor: activeIntro.border,
                    }}
                  >
                    <div
                      aria-hidden="true"
                      className="hidden lg:block absolute -right-[8px] bottom-3 h-3.5 w-3.5 rotate-45 border-r-2 border-t-2"
                      style={{
                        backgroundColor: activeIntro.bg,
                        borderColor: activeIntro.border,
                      }}
                    />
                    <p className="text-[10px] font-bold uppercase tracking-wider text-white/80">
                      {activeIntro.title}
                    </p>
                    <p className="mt-1 text-[11.5px] leading-snug text-white">
                      {activeIntro.text}
                    </p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Theros USB Precautions Speech Bubble (for USB incidents only) */}
            <AnimatePresence>
              {showBubble && session && isUsbSession && (
                <motion.div
                  ref={bubbleRef}
                  key={`theros-prec-${session.message_id}`}
                  initial={reducedMotion ? false : { opacity: 0, scale: 0.92, y: 8 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  exit={reducedMotion ? { opacity: 0 } : { opacity: 0, scale: 0.94, y: 4 }}
                  transition={{ duration: 0.22 }}
                  className="relative z-30 mb-3 w-full max-w-[295px] lg:absolute lg:right-[calc(100%-10px)] lg:-top-16 lg:mb-0 lg:w-[275px]"
                >
                  <div className="relative rounded-2xl rounded-br-sm border-2 border-[#7f1d1d] bg-[#991b1b] p-3 shadow-md">
                    <div
                      aria-hidden="true"
                      className="hidden lg:block absolute -right-[8px] bottom-3 h-3.5 w-3.5 rotate-45 border-r-2 border-t-2 border-[#7f1d1d] bg-[#991b1b]"
                    />
                    <div
                      aria-hidden="true"
                      className="lg:hidden absolute -bottom-[8px] left-1/2 -translate-x-1/2 h-3.5 w-3.5 rotate-45 border-b-2 border-r-2 border-[#7f1d1d] bg-[#991b1b]"
                    />

                    <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-red-100">
                      USB Precautions (Theros)
                    </p>
                    <ul className="space-y-1.5 text-[11px] leading-snug text-white">
                      {displayedPrecautions.map((item) => (
                        <li key={item.text} className="flex items-start gap-1.5">
                          {item.learned ? (
                            <Sparkles className="mt-0.5 h-3 w-3 shrink-0 text-amber-200" />
                          ) : (
                            <CheckCircle2 className="mt-0.5 h-3 w-3 shrink-0 text-red-200" />
                          )}
                          <span>{item.text}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            <button
              type="button"
              onClick={() => {
                if (decodedVisible && isUsbSession) setBubbleDismissed(false)
              }}
              title={decodedVisible && isUsbSession ? 'Click to view Theros USB precautions' : undefined}
              className={decodedVisible && isUsbSession ? 'cursor-pointer focus:outline-none' : 'cursor-default focus:outline-none'}
            >
              <RobotAgentAvatar
                accent="emerald"
                speaking={therosActive}
                waving={therosWaving}
                alarm={usbAlarm}
                label="Theros"
              />
            </button>
            <h3 className="mt-1 text-sm font-bold text-slate-100">
              Theros — USB Sentinel
            </h3>
            <span
              className={`mt-1 rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                usbAlarm
                  ? 'border-red-500 bg-red-500/20 text-red-300'
                  : 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300'
              }`}
            >
              {usbAlarm
                ? 'READY TO RESOLVE'
                : activeIntro?.speaker === 'theros'
                  ? 'SPEAKING'
                  : 'USB GUARD'}
            </span>
          </div>
        </div>
      </section>

      {/* ==================== SEPARATE SECTION: INCOMING & RECEIVED EVENT TABLES ==================== */}
      <section
        aria-label="Incoming and Received Event Tables"
        className="grid gap-4 lg:grid-cols-2"
      >
        {/* Left Table: Incoming Event (Agent A Input) */}
        <div className="sail-panel overflow-hidden border-cyan-500/25">
          <div className="flex items-center justify-between border-b border-sail-border/70 bg-cyan-500/5 px-4 py-3">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
              Incoming Event · Oona
            </h4>
            <span className="font-mono text-[11px] text-slate-400">
              {session ? `${session.event_id} (${session.original_event.device_id})` : 'Standby'}
            </span>
          </div>
          <table className="w-full text-left text-xs">
            <tbody className="divide-y divide-sail-border/50">
              {[
                [
                  'Input Problem',
                  session
                    ? session.incident_text || `${session.original_event.device_id} telemetry`
                    : '—',
                ],
                ['Device ID', session ? session.original_event.device_id : '—'],
                ['Failed Logins', session ? String(session.original_event.failed_logins) : '—'],
                ['Requests / Min', session ? session.original_event.requests_per_minute.toFixed(1) : '—'],
                ['Data Transfer', session ? `${session.original_event.data_transfer_mb.toFixed(1)} MB` : '—'],
                ['Connection Freq.', session ? session.original_event.connection_frequency.toFixed(1) : '—'],
                [
                  'Detected Threat',
                  session && stage >= 2
                    ? session.classifier_result.threat_type.replace(/_/g, ' ')
                    : '—',
                ],
              ].map(([label, value]) => (
                <tr key={label} className="hover:bg-sail-panel/50">
                  <td className="px-4 py-2 text-slate-400 whitespace-nowrap">{label}</td>
                  <td className="px-4 py-2 text-right font-mono font-medium text-slate-100">
                    {value}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Right Table: Received & Decoded Event (Agent B Output + Precautions) */}
        <div className="sail-panel overflow-hidden border-violet-500/25">
          <div className="flex items-center justify-between border-b border-sail-border/70 bg-violet-500/5 px-4 py-3">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Received &amp; Decoded Event · Dos
            </h4>
            <span className="font-mono text-[11px] text-slate-400">
              {stage >= 5 && session ? session.formatted_message : 'Listening'}
            </span>
          </div>
          <table className="w-full text-left text-xs">
            <tbody className="divide-y divide-sail-border/50">
              <tr className="hover:bg-sail-panel/50">
                <td className="px-4 py-2 text-slate-400 whitespace-nowrap">Received Signal</td>
                <td className="px-4 py-2 text-right font-mono font-semibold text-amber-300">
                  {stage >= 5 && session ? session.formatted_message : '—'}
                </td>
              </tr>
              <tr className="hover:bg-sail-panel/50">
                <td className="px-4 py-2 text-slate-400 whitespace-nowrap">Decoded Threat</td>
                <td className="px-4 py-2 text-right font-semibold capitalize text-slate-100">
                  {decodedVisible
                    ? session.decoded_prediction.predicted_threat.replace(/_/g, ' ')
                    : '—'}
                </td>
              </tr>
              <tr className="hover:bg-sail-panel/50">
                <td className="px-4 py-2 text-slate-400 whitespace-nowrap">Predicted Risk</td>
                <td
                  className={`px-4 py-2 text-right font-mono font-bold uppercase ${
                    decodedVisible
                      ? RISK_TEXT_COLOR[session.decoded_prediction.predicted_risk] ?? 'text-slate-100'
                      : 'text-slate-400'
                  }`}
                >
                  {decodedVisible ? session.decoded_prediction.predicted_risk : '—'}
                </td>
              </tr>
              <tr className="hover:bg-sail-panel/50">
                <td className="px-4 py-2 text-slate-400 whitespace-nowrap">Affected Device</td>
                <td className="px-4 py-2 text-right font-mono font-semibold text-cyan-300">
                  {decodedVisible ? session.decoded_prediction.predicted_device : '—'}
                </td>
              </tr>
              {[0, 1, 2].map((idx) => (
                <tr key={`prec-${idx}`} className="hover:bg-sail-panel/50">
                  <td className="px-4 py-2 text-slate-400 whitespace-nowrap">
                    Precaution {idx + 1}
                  </td>
                  <td className="px-4 py-2 text-right font-medium text-emerald-300">
                    {decodedVisible && displayedPrecautions[idx]
                      ? displayedPrecautions[idx].text
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
