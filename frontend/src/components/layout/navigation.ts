import {
  Activity,
  BarChart3,
  FlaskConical,
  LayoutDashboard,
  Radio,
  ScrollText,
  Settings,
  ShieldAlert,
  User,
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
    subtitle: 'Cybersecurity Intelligence Center',
    icon: LayoutDashboard,
    stage: 2,
  },
  {
    id: 'communication',
    label: 'Agent Communication',
    path: '/communication',
    subtitle: 'Emergent Symbolic Protocol Lab (Agent A ↔ Agent B)',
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
    id: 'profile',
    label: 'Profile',
    path: '/profile',
    subtitle: 'Supervisor Account & Preferences',
    icon: User,
    stage: 8,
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
