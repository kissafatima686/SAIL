import {
  Activity,
  BarChart3,
  FlaskConical,
  FolderLock,
  LayoutDashboard,
  Radio,
  ScrollText,
  Settings,
  ShieldAlert,
  type LucideIcon,
} from 'lucide-react'

export interface NavItem {
  id: string
  label: string
  path: string
  subtitle: string
  icon: LucideIcon
  stage: number
  badge?: string
}

export const NAV_ITEMS: NavItem[] = [
  {
    id: 'overview',
    label: 'Overview',
    path: '/',
    subtitle: 'Simulated Network Defense & Telemetry Hub',
    icon: LayoutDashboard,
    stage: 2,
  },
  {
    id: 'communication',
    label: 'Agent Communication',
    path: '/communication',
    subtitle: 'Emergent Symbolic Protocol Lab (Oona ↔ Dos ↔ Theros)',
    icon: Radio,
    stage: 3,
    badge: 'Core',
  },
  {
    id: 'threats',
    label: 'Threat Monitoring',
    path: '/threats',
    subtitle: 'Simulated Host Alerts & Threat Triage',
    icon: ShieldAlert,
    stage: 4,
  },
  {
    id: 'quarantine',
    label: 'Quarantine',
    path: '/quarantine',
    subtitle: 'Theros USB Quarantine Vault & Isolated Files',
    icon: FolderLock,
    stage: 4,
  },
  {
    id: 'logs',
    label: 'Activity Logs',
    path: '/logs',
    subtitle: 'Append-Only Audit & Communication History',
    icon: ScrollText,
    stage: 5,
  },
  {
    id: 'reports',
    label: 'Reports & Analytics',
    path: '/reports',
    subtitle: 'Measured Detection & Protocol Performance',
    icon: BarChart3,
    stage: 6,
  },
  {
    id: 'experiments',
    label: 'Experiments',
    path: '/experiments',
    subtitle: 'Noise Robustness, Generalization & Ablations',
    icon: FlaskConical,
    stage: 7,
  },
  {
    id: 'settings',
    label: 'Settings',
    path: '/settings',
    subtitle: 'System Configuration & Model Metadata',
    icon: Settings,
    stage: 8,
  },
]

export const SIDEBAR_SYSTEM_ICON = Activity
