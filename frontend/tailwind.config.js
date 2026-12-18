/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        sail: {
          bg: '#060b16',
          surface: '#0c1425',
          panel: '#111c33',
          elevated: '#162440',
          border: '#1e2e4f',
          cyan: '#06b6d4',
          violet: '#8b5cf6',
          emerald: '#10b981',
          amber: '#f59e0b',
          crimson: '#ef4444',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        'glow-cyan': '0 0 24px -6px rgba(6, 182, 212, 0.35)',
        'glow-violet': '0 0 24px -6px rgba(139, 92, 246, 0.35)',
        'panel': '0 8px 30px -12px rgba(0, 0, 0, 0.65)',
      },
    },
  },
  plugins: [],
}
