/**
 * API Types — 1:1 mapping of backend Pydantic models.
 */

// ── Request ──

export interface BaziIntakePayload {
  name: string;
  gender: "male" | "female";
  birth_year: number;
  birth_month: number;
  birth_day: number;
  birth_hour: number;
  birth_minute: number;
  birthPlace: string;
}

// ── Response sub-types ──

export interface PillarInfo {
  gan: string;
  zhi: string;
  ganzhi: string;
  element_gan: string;
  element_zhi: string;
}

export interface InferenceConclusion {
  rule_name: string;
  rule_id: string;
  confidence: number;
  texts: string[];
  schools: string[];
  description?: string;
  aspect?: string;
}

export interface SchoolVerdict {
  school: string;
  display_name: string;
  body_strength: string;
  pattern_type: string;
  climate_needed: boolean;
}

export interface ConsensusAspect {
  aspect: string;
  agreement: string;
  confidence: number;
  conclusions: Record<string, unknown>[];
}

export interface GovernanceRiskItem {
  type: string;
  severity: string;
  description: string;
}

export interface GovernanceAssessment {
  overall_score: number;
  band: string;
  risks: GovernanceRiskItem[];
  boundary_violations: string[];
  recommended_confidence_modifier: number;
}

export interface ElementDynamics {
  element: string;
  count: number;
  strength: string;
}

export interface LifePhaseInfo {
  phase: string;
  age_range: number[];
  dominant_element: string;
  description: string;
}

export interface TimelineData {
  phases: LifePhaseInfo[];
  da_yun_sequence: Record<string, unknown>[];
  start_age: number;
  key_transition_years: number[];
}

// ── Main response ──

export interface BaziInferenceResponse {
  accepted: boolean;
  message: string;
  request_id: string;
  pillars: Record<string, PillarInfo>;
  pillar_strings: Record<string, string>;
  day_stem: string;
  month_branch: string;
  four_pillars: string;
  matched_count: number;
  resolved_count: number;
  conclusions: InferenceConclusion[];
  schools: SchoolVerdict[];
  consensus: ConsensusAspect[];
  schools_map: Record<string, SchoolConclusionEntry[]>;
  strength: string;
  yong_shen: string;
  governance: GovernanceAssessment;
  elements: ElementDynamics[];
  timeline: TimelineData;
  summary: string;
}

export interface SchoolConclusionEntry {
  rule_name: string;
  confidence: number;
  text: string;
}

// ── SSE event ──

export interface SSEStepEvent {
  step: number;
  status: "running" | "done" | "error" | "complete";
  label: string;
  error?: string;
  [key: string]: unknown;
}
