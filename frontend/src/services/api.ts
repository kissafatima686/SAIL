import type { SystemHealthStatus } from '../types/sail'

export const API_BASE_URL = '/api'

export interface OverviewResponse {
  health: {
    status: string
    backend_connected: boolean
    python_version: string
    model_version: string
    vocab_size: number
    message_length: number
    preprocessor_ready: boolean
    anomaly_detector_ready: boolean
    threat_classifier_ready: boolean
    agent_a_ready: boolean
    agent_b_ready: boolean
    dataset_available: boolean
    simulation_running: boolean
    pending_approvals: number
    agent_runtime_error: string | null
  }
  network: {
    is_running: boolean
    started_at: string | null
    total_events_processed: number
    device_count: number
    devices: Record<
      string,
      {
        device_id: string
        role: string
        description: string
        criticality: string
        status: string
        active_alerts: number
        last_updated: string
      }
    >
  }
  log_summary: {
    total_records: number
    total_communications: number
    unique_signals_logged: number
    proposed_actions: Record<string, number>
    approval_decisions: Record<string, number>
    decoding_failures: number
    invalid_action_requests: number
  }
  pending_approvals_count: number
  recent_communications: Array<{
    message_id: string
    timestamp: string
    event_id: string
    affected_device: string
    encoded_message: number[]
    decoded_prediction: {
      predicted_threat: string
      predicted_risk: string
      predicted_device: string
      threat_confidence?: number
      risk_confidence?: number
      device_confidence?: number
    }
    confidence: number
    proposed_action: string
    proposed_action_display: string
    solution_reason?: string
    approval_status: string
    execution_status: string
  }>
  measured_metrics: {
    threat_classifier_accuracy: number | null
    threat_classifier_f1_macro: number | null
    anomaly_detector_f1: number | null
    anomaly_detector_fpr: number | null
    emergent_joint_match: number | null
    emergent_rec_rate: number | null
    emergent_topsim: number | null
    emergent_bytes: number | null
  }
}

/**
 * Checks whether the SAIL Python backend API bridge is reachable.
 * Never fakes an "Online" status — returns backendConnected: false when offline.
 */
export async function checkBackendHealth(): Promise<SystemHealthStatus> {
  const checkedAt = new Date().toISOString()
  try {
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 1800)
    const res = await fetch(`${API_BASE_URL}/health`, {
      signal: controller.signal,
      headers: { Accept: 'application/json' },
    })
    window.clearTimeout(timeout)

    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`)
    }
    const data = await res.json()
    return {
      backendConnected: true,
      mode: 'live',
      checkedAt,
      modelVersion: String(data.model_version ?? 'sail-comm-v1.0'),
      agentAReady: Boolean(data.agent_a_ready ?? true),
      agentBReady: Boolean(data.agent_b_ready ?? true),
      datasetAvailable: Boolean(data.dataset_available ?? true),
      detail: `Connected to local SAIL Python API (Python ${data.python_version ?? '3.11'})`,
    }
  } catch {
    return {
      backendConnected: false,
      mode: 'preview',
      checkedAt,
      modelVersion: 'sail-comm-v1.0',
      agentAReady: false,
      agentBReady: false,
      datasetAvailable: false,
      detail: 'Python API bridge offline — start `python -m api.server` to connect live backend',
    }
  }
}

export async function fetchOverview(): Promise<OverviewResponse> {
  const res = await fetch(`${API_BASE_URL}/overview`, {
    headers: { Accept: 'application/json' },
  })
  if (!res.ok) {
    throw new Error(`Failed to fetch overview (HTTP ${res.status})`)
  }
  return res.json()
}

export interface PrecautionItem {
  text: string
  learned: boolean
  times_confirmed: number
}

export interface AnalyzeResponse {
  input_mode:
    | 'structured_scenario'
    | 'text_to_synthetic_event'
    | 'custom_telemetry'
    | 'recorded_sample'
  incident_text: string
  message_id: string
  event_id: string
  timestamp: string
  model_version: string
  original_event: {
    event_id: string
    device_id: string
    failed_logins: number
    requests_per_minute: number
    data_transfer_mb: number
    unusual_access: number
    connection_frequency: number
    hour_of_day: number
    event_duration: number
    label?: number
    threat_type?: string
    risk_level?: string
  }
  anomaly_result: {
    anomaly_score: number
    prediction: number
    is_anomaly: boolean
  }
  classifier_result: {
    threat_type: string
    threat_confidence: number
    risk_level?: string
  }
  transmitted_symbols: number[]
  received_symbols: number[]
  formatted_message: string
  channel_latency_ms: number
  decoded_prediction: {
    predicted_threat: string
    threat_confidence: number
    predicted_risk: string
    risk_confidence: number
    predicted_device: string
    device_confidence: number
    overall_confidence: number
    min_confidence?: number
    threat_display?: string
    risk_display?: string
  }
  precautions?: PrecautionItem[]
  review_pass?: number
  recommendation: {
    action_id: string
    recommended_action: string
    action_display: string
    target_device: string
    requires_approval: boolean
    rationale: string
    approval_status: string
    execution_status: string
  }
}

export interface CustomTelemetryInput {
  device_id: string
  failed_logins: number
  requests_per_minute: number
  data_transfer_mb: number
  unusual_access: number
  connection_frequency: number
  hour_of_day: number
  event_duration: number
}

export async function teachAgentMeasure(
  threat_type: string,
  measure: string,
  incident_text = '',
): Promise<{ threat_type: string; precautions: PrecautionItem[] }> {
  const res = await fetch(`${API_BASE_URL}/feedback/measure`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify({ threat_type, measure, incident_text }),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.error ?? `Failed to save measure (HTTP ${res.status})`)
  }
  return res.json()
}

export interface UsbThreatFinding {
  threat_key: string
  signature: string
  attack_name: string
  mapped_threat_type: string
  risk_level: string
  severity_score: number
  drive: string
  file_name: string
  file_path: string
  file_size_bytes: number
  behavior: string
  potential_impact: string
  theros_remediation: string
  telemetry_profile: CustomTelemetryInput
}

export interface UsbDriveInfo {
  drive: string
  letter: string
  label: string
  threat_count: number
  status: 'clean' | 'infected_alert'
  findings: UsbThreatFinding[]
}

export interface UsbQuarantineRecord {
  timestamp: string
  resolved_by: string
  drive: string
  attack_name: string
  threat_key: string
  risk_level?: string
  severity_score?: number
  signature?: string
  file_size_bytes?: number
  behavior?: string
  potential_impact?: string
  theros_remediation?: string
  original_path: string
  quarantine_path: string
  status: string
}

export interface UsbStatusResponse {
  usb_connected: boolean
  alarm_active: boolean
  drives: UsbDriveInfo[]
  findings: UsbThreatFinding[]
  quarantine_history: UsbQuarantineRecord[]
}

export async function fetchUsbStatus(): Promise<UsbStatusResponse> {
  const res = await fetch(`${API_BASE_URL}/usb/status`, {
    headers: { Accept: 'application/json' },
  })
  if (!res.ok) {
    throw new Error(`USB status failed (HTTP ${res.status})`)
  }
  return res.json()
}

export async function seedUsbDemoThreats(
  drive: string,
  threat_keys?: string[],
): Promise<{ drive: string; created_files: Array<{ attack_name: string; file_path: string }> }> {
  const res = await fetch(`${API_BASE_URL}/usb/seed`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ drive, threat_keys }),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.error ?? `Failed to seed USB demo files (HTTP ${res.status})`)
  }
  return res.json()
}

export async function quarantineUsbThreats(drive?: string): Promise<{
  quarantined_count: number
  quarantined_files: UsbQuarantineRecord[]
  quarantine_dir: string
}> {
  const res = await fetch(`${API_BASE_URL}/usb/quarantine`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify(drive ? { drive } : {}),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.error ?? `USB quarantine failed (HTTP ${res.status})`)
  }
  return res.json()
}

export async function deleteQuarantinedFile(
  quarantine_path: string,
): Promise<{ deleted: string; remaining_count: number }> {
  const res = await fetch(`${API_BASE_URL}/usb/quarantine/delete`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ quarantine_path }),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.error ?? `Delete failed (HTTP ${res.status})`)
  }
  return res.json()
}

export async function analyzeIncident(payload: {
  incident_text?: string
  threat_type?: string
  device_id?: string
  target_risk?: string
  custom_event?: CustomTelemetryInput
  review_pass?: number
}): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_BASE_URL}/analyze`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify(payload),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.error || `Analyze request failed (HTTP ${res.status})`)
  }
  return data
}

export interface DecodeSymbolsResponse {
  decoded: {
    predicted_threat: string
    threat_display: string
    threat_confidence: number
    predicted_risk: string
    risk_display: string
    risk_confidence: number
    predicted_device: string
    device_confidence: number
    overall_confidence: number
    formatted_message: string
    model_version: string
  }
  recommendation: {
    recommended_action: string
    action_display: string
    target_device: string
    requires_approval: boolean
    rationale: string
  }
}

export async function decodeSymbols(symbols: number[]): Promise<DecodeSymbolsResponse> {
  const res = await fetch(`${API_BASE_URL}/decode`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify({ symbols }),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.error || `Symbol decoding failed (HTTP ${res.status})`)
  }
  return data
}

export async function submitApprovalDecision(
  actionId: string,
  decision: 'approve' | 'reject' | 'review',
  notes = '',
): Promise<{
  request: {
    action_id: string
    approval_status: string
    execution_status: string
  }
  simulation_outcome: {
    device_id: string
    previous_status: string
    new_status: string
  } | null
}> {
  const res = await fetch(
    `${API_BASE_URL}/approvals/${encodeURIComponent(actionId)}/decision`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify({
        decision,
        reviewer: 'human_supervisor',
        notes,
      }),
    },
  )
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.error || `Decision failed (HTTP ${res.status})`)
  }
  return data
}

export interface LoggedCommunicationItem {
  record_type?: string
  message_id: string
  timestamp: string
  sender_id: string
  receiver_id: string
  event_id: string
  affected_device: string
  encoded_message: number[]
  decoded_prediction: {
    predicted_threat: string
    predicted_risk: string
    predicted_device: string
    threat_confidence?: number
    risk_confidence?: number
    device_confidence?: number
  }
  confidence: number
  model_version: string
  proposed_action: string
  proposed_action_display: string
  solution_reason?: string
  approval_status: string
  execution_status: string
  original_event_summary?: Record<string, unknown>
}

export interface ApprovalRequestItem {
  action_id: string
  message_id: string
  event_id: string
  target_device: string
  proposed_action: string
  action_display: string
  predicted_threat: string
  predicted_risk: string
  confidence: number
  rationale: string
  approval_status: string
  execution_status: string
  created_at: string
  decided_at: string | null
  reviewer: string | null
  reviewer_notes: string
}

export async function fetchThreats(): Promise<{
  network: OverviewResponse['network']
  communications: LoggedCommunicationItem[]
}> {
  const res = await fetch(`${API_BASE_URL}/threats`, {
    headers: { Accept: 'application/json' },
  })
  if (!res.ok) throw new Error(`Failed to fetch threats (HTTP ${res.status})`)
  return res.json()
}

export async function fetchApprovals(): Promise<{
  total: number
  pending: number
  requests: ApprovalRequestItem[]
}> {
  const res = await fetch(`${API_BASE_URL}/approvals`, {
    headers: { Accept: 'application/json' },
  })
  if (!res.ok) throw new Error(`Failed to fetch approvals (HTTP ${res.status})`)
  return res.json()
}

export interface AuditLogRecord {
  record_type: string
  timestamp: string
  message_id?: string
  action_id?: string
  event_id?: string
  sender_id?: string
  receiver_id?: string
  affected_device?: string
  encoded_message?: number[]
  decoded_prediction?: {
    predicted_threat?: string
    predicted_risk?: string
    predicted_device?: string
    threat_confidence?: number
    risk_confidence?: number
    device_confidence?: number
  }
  confidence?: number
  model_version?: string
  proposed_action?: string
  proposed_action_display?: string
  solution_reason?: string
  approval_status?: string
  execution_status?: string
  reviewer?: string
  notes?: string
  reason?: string
  error?: string
  previous_status?: string
  new_status?: string
  original_event_summary?: Record<string, unknown>
  [key: string]: unknown
}

export async function fetchLogs(): Promise<{
  summary: OverviewResponse['log_summary']
  records: AuditLogRecord[]
}> {
  const res = await fetch(`${API_BASE_URL}/logs`, {
    headers: { Accept: 'application/json' },
  })
  if (!res.ok) throw new Error(`Failed to fetch audit logs (HTTP ${res.status})`)
  return res.json()
}

export async function fetchEventStory(eventId: string): Promise<{
  event_id: string
  found: boolean
  chronological_records: AuditLogRecord[]
}> {
  const res = await fetch(
    `${API_BASE_URL}/logs?event_id=${encodeURIComponent(eventId)}`,
    { headers: { Accept: 'application/json' } },
  )
  if (!res.ok) throw new Error(`Failed to fetch event story (HTTP ${res.status})`)
  return res.json()
}

export interface ReportsResponse {
  detection: {
    anomaly_detection: {
      test: {
        accuracy: number
        precision: number
        recall: number
        f1: number
        false_positive_rate: number
        confusion_matrix: number[][]
      }
    }
    threat_classification: {
      test: {
        accuracy: number
        precision_macro: number
        recall_macro: number
        f1_macro: number
        confusion_matrix: number[][]
      }
    }
  } | null
  training: {
    model_version: string
    training_time_seconds: number
    config: {
      vocab_size: number
      message_length: number
      best_epoch: number
      epochs_run: number
    }
    untrained_validation: {
      loss: number
      threat_acc: number
      risk_acc: number
      device_acc: number
      joint_exact_match: number
    }
    best_validation: {
      loss: number
      threat_acc: number
      risk_acc: number
      device_acc: number
      joint_exact_match: number
      unique_messages: number
    }
    history: Array<{
      epoch: number
      train_loss: number
      val_loss: number
      val_threat_acc: number
      val_risk_acc: number
      val_device_acc: number
      val_joint_exact_match: number
    }>
  } | null
  experiments: {
    protocol_comparison: Record<
      string,
      {
        method: string
        samples: number
        threat_accuracy: number
        risk_accuracy: number
        device_accuracy: number
        joint_exact_match: number
        correct_recommendation_rate: number
        incorrect_recommendation_rate: number
        overall_task_success_rate: number
        avg_message_bytes: number
        avg_message_length: number
        latency_ms_per_msg: number
        training_time_seconds?: number
        topographic_similarity?: number
        unique_messages?: number
        sample_message?: string
      }
    >
    noise_robustness: {
      rates: number[]
      corruption: {
        emergent: Array<{ noise_rate: number; joint_exact_match: number; correct_recommendation_rate: number; threat_accuracy: number }>
        manual_codebook: Array<{ noise_rate: number; joint_exact_match: number; correct_recommendation_rate: number; threat_accuracy: number }>
      }
      dropout: {
        emergent: Array<{ noise_rate: number; joint_exact_match: number; correct_recommendation_rate: number; threat_accuracy: number }>
        manual_codebook: Array<{ noise_rate: number; joint_exact_match: number; correct_recommendation_rate: number; threat_accuracy: number }>
      }
    }
    unseen_combination_generalization: {
      holdout_combinations: string[][]
      train_seen_count: number
      test_seen_count: number
      test_unseen_count: number
      seen_test_metrics: {
        samples: number
        threat_accuracy: number
        risk_accuracy: number
        device_accuracy: number
        joint_exact_match: number
        correct_recommendation_rate: number
      }
      unseen_test_metrics: {
        samples: number
        threat_accuracy: number
        risk_accuracy: number
        device_accuracy: number
        joint_exact_match: number
        correct_recommendation_rate: number
      }
      limitation_note: string
    }
    message_length_ablation: Array<{
      message_length: number
      avg_message_bytes: number
      threat_accuracy: number
      risk_accuracy: number
      device_accuracy: number
      joint_exact_match: number
      topographic_similarity: number
      training_time_seconds: number
    }>
  } | null
}

export async function fetchReports(): Promise<ReportsResponse> {
  const res = await fetch(`${API_BASE_URL}/reports`, {
    headers: { Accept: 'application/json' },
  })
  if (!res.ok) throw new Error(`Failed to fetch reports (HTTP ${res.status})`)
  return res.json()
}
