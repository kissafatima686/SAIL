import { motion, useReducedMotion } from 'framer-motion'

interface RobotAgentAvatarProps {
  /** 'cyan' for Oona, 'violet' for Dos, 'emerald' for Theros */
  accent: 'cyan' | 'violet' | 'emerald'
  /** True when this agent is actively processing / speaking / decoding */
  speaking: boolean
  /** True when this agent is waving hello during intro */
  waving?: boolean
  /** True when a USB threat alarm is active — turns robot FULL RED and vibrates */
  alarm?: boolean
  label: string
}

export function RobotAgentAvatar({
  accent,
  speaking,
  waving = false,
  alarm = false,
  label,
}: RobotAgentAvatarProps) {
  const reducedMotion = useReducedMotion()
  const isCyan = accent === 'cyan'

  const glowColor = alarm
    ? '#ef4444'
    : accent === 'cyan'
      ? '#22d3ee'
      : accent === 'violet'
        ? '#a78bfa'
        : '#34d399'
  const glowSoft = alarm
    ? 'rgba(239, 68, 68, 0.65)'
    : accent === 'cyan'
      ? 'rgba(6, 182, 212, 0.45)'
      : accent === 'violet'
        ? 'rgba(139, 92, 246, 0.45)'
        : 'rgba(16, 185, 129, 0.45)'
  const idSuffix = `${accent}-${alarm ? 'alarm' : 'calm'}`
  const bodyGradId = `robotBody-${idSuffix}`
  const headGradId = `robotHead-${idSuffix}`
  const visorGradId = `robotVisor-${idSuffix}`
  const armGradId = `robotArm-${idSuffix}`

  return (
    <div
      className="relative flex h-36 w-36 items-center justify-center select-none"
      aria-label={`${label} animated robot avatar`}
    >
      {/* Ambient aura ring when speaking */}
      <motion.div
        className="pointer-events-none absolute inset-2 rounded-full"
        style={{
          background: `radial-gradient(circle, ${glowSoft} 0%, transparent 70%)`,
        }}
        animate={
          (alarm || speaking) && !reducedMotion
            ? {
                scale: alarm ? [0.95, 1.24, 0.95] : [0.95, 1.15, 0.95],
                opacity: alarm ? [0.65, 1, 0.65] : [0.5, 0.9, 0.5],
              }
            : { scale: 1, opacity: 0.25 }
        }
        transition={{ duration: alarm ? 0.55 : 1.5, repeat: Infinity, ease: 'easeInOut' }}
      />

      {/* Floating Robot SVG modeled after sleek hovering AI bot */}
      <motion.svg
        viewBox="0 0 200 215"
        overflow="visible"
        className={`relative z-10 h-36 w-36 ${
          alarm
            ? 'drop-shadow-[0_0_22px_rgba(239,68,68,0.85)]'
            : 'drop-shadow-[0_10px_18px_rgba(0,0,0,0.65)]'
        }`}
        animate={
          reducedMotion
            ? undefined
            : alarm
              ? { x: [-3.5, 3.5, -3, 3, -2, 2, 0], rotate: [-2.5, 2.5, -2, 2, 0], y: [-3, 1, -3] }
              : { y: speaking ? [-4, 2, -4] : [-2, 3, -2] }
        }
        transition={{
          duration: alarm ? 0.36 : speaking ? 1.4 : 2.8,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
      >
        <defs>
          <linearGradient id={headGradId} x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor={alarm ? '#fecaca' : '#f8fafc'} />
            <stop offset="65%" stopColor={alarm ? '#ef4444' : '#dce3ee'} />
            <stop offset="100%" stopColor={alarm ? '#991b1b' : '#aeb9cc'} />
          </linearGradient>
          <linearGradient id={bodyGradId} x1="15%" y1="0%" x2="85%" y2="100%">
            <stop offset="0%" stopColor={alarm ? '#fca5a5' : '#f1f5f9'} />
            <stop offset="55%" stopColor={alarm ? '#dc2626' : '#d3dce9'} />
            <stop offset="100%" stopColor={alarm ? '#7f1d1d' : '#94a3b8'} />
          </linearGradient>
          <linearGradient id={armGradId} x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor={alarm ? '#f87171' : '#e2e8f0'} />
            <stop offset="100%" stopColor={alarm ? '#7f1d1d' : '#94a3b8'} />
          </linearGradient>
          <radialGradient id={visorGradId} cx="50%" cy="35%" r="65%">
            <stop offset="0%" stopColor={alarm ? '#3b0a0a' : '#12263a'} />
            <stop offset="65%" stopColor={alarm ? '#1f0505' : '#081320'} />
            <stop offset="100%" stopColor="#030712" />
          </radialGradient>
        </defs>

        {/* Ground hover shadow */}
        <motion.ellipse
          cx="100"
          cy="202"
          rx="30"
          ry="5.5"
          fill="#000000"
          opacity="0.4"
          animate={
            reducedMotion
              ? undefined
              : { rx: speaking ? [26, 32, 26] : [28, 32, 28], opacity: [0.3, 0.5, 0.3] }
          }
          transition={{ duration: speaking ? 1.4 : 2.8, repeat: Infinity, ease: 'easeInOut' }}
        />

        {/* Left Arm (Doss waves with left arm facing center) */}
        <motion.path
          d="M 58 118 C 36 124 27 152 34 166 C 39 175 51 171 54 159 C 57 146 61 134 64 126 Z"
          fill={`url(#${armGradId})`}
          animate={
            waving && !isCyan && !reducedMotion
              ? { rotate: [105, 140, 95, 140, 105] }
              : speaking && !reducedMotion
                ? { rotate: [0, -7, 3, -5, 0] }
                : { rotate: [0, -2, 0] }
          }
          style={{ transformOrigin: '58px 124px' }}
          transition={{
            duration: waving && !isCyan ? 0.75 : speaking ? 0.9 : 2.6,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        />

        {/* Right Arm (Oona waves with right arm facing center) */}
        <motion.path
          d="M 142 118 C 164 124 173 152 166 166 C 161 175 149 171 146 159 C 143 146 139 134 136 126 Z"
          fill={`url(#${armGradId})`}
          animate={
            waving && isCyan && !reducedMotion
              ? { rotate: [-105, -140, -95, -140, -105] }
              : speaking && !reducedMotion
                ? { rotate: [0, 7, -3, 5, 0] }
                : { rotate: [0, 2, 0] }
          }
          style={{ transformOrigin: '142px 124px' }}
          transition={{
            duration: waving && isCyan ? 0.75 : speaking ? 0.9 : 2.6,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        />

        {/* Rounded Hovering Body */}
        <path
          d="M 58 126 C 58 106 142 106 142 126 C 142 166 124 186 100 186 C 76 186 58 166 58 126 Z"
          fill={`url(#${bodyGradId})`}
        />
        {/* Body glossy specular highlight */}
        <path
          d="M 68 126 C 68 115 79 112 86 116 C 78 124 75 138 75 150 C 69 144 68 135 68 126 Z"
          fill="#ffffff"
          opacity="0.55"
        />
        {/* Subtle torso seam line */}
        <path
          d="M 63 154 L 82 159 L 82 164 L 118 164 L 118 159 L 137 154"
          fill="none"
          stroke="#94a3b8"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          opacity="0.7"
        />

        {/* Neck */}
        <rect x="82" y="96" width="36" height="16" rx="8" fill="#94a3b8" />

        {/* Top Head Crest */}
        <rect x="80" y="20" width="40" height="14" rx="7" fill="#cbd5e1" />

        {/* Side Ear Pods */}
        <rect x="33" y="50" width="16" height="32" rx="8" fill="#cbd5e1" />
        <rect x="151" y="50" width="16" height="32" rx="8" fill="#cbd5e1" />

        {/* Main Rounded Head Shell */}
        <rect
          x="44"
          y="26"
          width="112"
          height="78"
          rx="32"
          fill={`url(#${headGradId})`}
        />
        {/* Top head gloss */}
        <path
          d="M 62 34 C 76 29 124 29 138 34"
          fill="none"
          stroke="#ffffff"
          strokeWidth="3.5"
          strokeLinecap="round"
          opacity="0.75"
        />

        {/* Dark Rounded Visor Face */}
        <rect
          x="55"
          y="37"
          width="90"
          height="56"
          rx="20"
          fill={`url(#${visorGradId})`}
          stroke={glowColor}
          strokeOpacity={speaking ? 0.6 : 0.25}
          strokeWidth="1.5"
        />

        {/* Glowing Happy Curved Eyes (with periodic blink) */}
        <motion.g
          animate={
            reducedMotion
              ? undefined
              : { scaleY: [1, 1, 0.12, 1, 1] }
          }
          style={{ transformOrigin: '100px 61px' }}
          transition={{
            duration: 4.2,
            times: [0, 0.88, 0.92, 0.96, 1],
            repeat: Infinity,
          }}
        >
          {/* Left Eye */}
          <path
            d="M 70 64 C 70 55 86 55 86 64 C 82 62 74 62 70 64 Z"
            fill={glowColor}
            style={{ filter: `drop-shadow(0 0 5px ${glowColor})` }}
          />
          {/* Right Eye */}
          <path
            d="M 114 64 C 114 55 130 55 130 64 C 126 62 118 62 114 64 Z"
            fill={glowColor}
            style={{ filter: `drop-shadow(0 0 5px ${glowColor})` }}
          />
        </motion.g>

        {/* Animated Muttering / Talking Lips (Mouth) */}
        <motion.g
          style={{ transformOrigin: '100px 76px' }}
          animate={
            reducedMotion
              ? undefined
              : speaking
                ? {
                    // Rapid muttering lip movement (syllable-like open/close/round cadence)
                    scaleY: [0.35, 1.35, 0.55, 1.2, 0.3, 1.4, 0.6, 1.0, 0.35],
                    scaleX: [1.05, 0.82, 1.15, 0.9, 1.1, 0.78, 1.05, 0.92, 1.05],
                  }
                : {
                    // Subtle idle micro-mutter / breathing smile
                    scaleY: [0.85, 1.0, 0.85],
                    scaleX: [1, 1.03, 1],
                  }
          }
          transition={{
            duration: speaking ? 0.85 : 2.6,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        >
          <path
            d="M 92 73 Q 100 74.5 108 73 C 108 81 92 81 92 73 Z"
            fill={glowColor}
            style={{ filter: `drop-shadow(0 0 6px ${glowColor})` }}
          />
        </motion.g>

        {/* Subtle Sound / Mutter Wave Arcs next to Head when Speaking */}
        {speaking && !reducedMotion && (
          <motion.g
            stroke={glowColor}
            strokeWidth="2"
            strokeLinecap="round"
            fill="none"
            animate={{ opacity: [0.15, 0.95, 0.15] }}
            transition={{ duration: 0.7, repeat: Infinity }}
          >
            {isCyan ? (
              <>
                <path d="M 171 58 Q 178 66 171 74" />
                <path d="M 177 52 Q 187 66 177 80" opacity="0.65" />
              </>
            ) : (
              <>
                <path d="M 29 58 Q 22 66 29 74" />
                <path d="M 23 52 Q 13 66 23 80" opacity="0.65" />
              </>
            )}
          </motion.g>
        )}
      </motion.svg>
    </div>
  )
}
