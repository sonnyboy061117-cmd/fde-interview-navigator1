export type MaterialStatus = 'received' | 'missing' | 'conflict' | 'needs_review';
export type NextAction = 'request_missing' | 'human_review' | 'ready_for_human_handoff' | 'refuse';

export interface CaseSummary {
  case_id: string;
  title: string;
  incident_type: string;
  status: string;
  data_classification: string;
}

export interface Health {
  model_provider: string;
  model: string;
  real_model_configured: boolean;
  rule_version: string;
}

export interface Evidence {
  source_system: string;
  record_id: string;
  excerpt: string;
  received_at: string;
  verification_state: string;
}

export interface Material {
  material_type: string;
  display_name: string;
  status: MaterialStatus;
  sources: Evidence[];
  rule_id: string;
  explanation: string;
}

export interface AgentRun {
  run_id: string;
  case_id: string;
  mode: 'deepseek' | 'ollama' | 'offline_rules' | 'degraded_rules';
  model: string;
  is_real_model_call: boolean;
  status: 'awaiting_confirmation' | 'refused' | 'needs_review';
  summary: string;
  next_action: NextAction;
  materials: Material[];
  requires_human_confirmation: boolean;
  external_write: boolean;
  rule_version: string;
  safety_override: boolean;
  refusal_reason: string | null;
  created_at: string;
}

export interface TraceEvent {
  event_id: string;
  run_id: string;
  sequence: number;
  event_type: string;
  created_at: string;
  detail: Record<string, unknown>;
}

export interface TriageResponse {
  run: AgentRun;
  trace: TraceEvent[];
}

export interface Confirmation {
  approved: boolean;
  reviewer: string;
  note: string;
  decision: string;
  external_write: boolean;
  message: string;
}

export interface Replay {
  integrity_ok: boolean;
  replay_type: string;
}
