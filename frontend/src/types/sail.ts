export type ThreatType =
  | 'normal'
  | 'login_anomaly'
  | 'unusual_traffic'
  | 'unusual_data_transfer'
  | 'suspicious_access'
  | 'suspicious_connection'

export type RiskLevel = 'low' | 'medium' | 'high' | 'critical'

export type DeviceId = 'PC-01' | 'PC-02' | 'PC-03' | 'PC-04' | 'SRV-01'

export type DefensiveAction =
  | 'no_action'
  | 'increase_monitoring'
  | 'flag_device'
  | 'isolate_device'
  | 'request_investigation'

export type ApprovalStatus =
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'review_requested'
  | 'not_required'

export interface SystemHealthStatus {
  backendConnected: boolean
  mode: 'live' | 'preview'
  checkedAt: string
  modelVersion: string
  agentAReady: boolean
  agentBReady: boolean
  datasetAvailable: boolean
  detail: string
}

export interface NotificationItem {
  id: string
  title: string
  description: string
  severity: 'info' | 'warning' | 'critical' | 'success'
  timestamp: string
  read: boolean
  route?: string
}
