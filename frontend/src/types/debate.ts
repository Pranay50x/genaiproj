/**
 * types/debate.ts
 *
 * TypeScript types mirroring backend Pydantic schemas:
 *   - models/debate_schemas.py
 *   - models/agent_output.py
 *   - models/input_schemas.py
 */

// ---------------------------------------------------------------------------
// Enums
// ---------------------------------------------------------------------------

export type InputFormat = "text" | "mermaid";

export type AnalysisScope =
  | "full"
  | "cost_vs_security"
  | "cost_vs_scalability"
  | "security_vs_scalability";

export type DebateMode = "parallel" | "sequential";

export type ExecutionGraphMode = "without_dag" | "with_dag";

export type StreamEventType =
  | "debate_started"
  | "round_started"
  | "node_started"
  | "node_completed"
  | "round_completed"
  | "validation_result"
  | "judge_started"
  | "judge_completed"
  | "debate_completed"
  | "error";

export type AgentRole =
  | "cost_optimist"
  | "security_paranoid"
  | "scalability_realist"
  | "judge";

export type Severity = "low" | "medium" | "high" | "critical";

export type Confidence = "low" | "medium" | "high";

// ---------------------------------------------------------------------------
// Request
// ---------------------------------------------------------------------------

export interface DebateRequest {
  description: string;
  input_format: InputFormat;
  analysis_scope: AnalysisScope;
  max_rounds: number;
  mode: DebateMode;
  include_judge: boolean;
}

// ---------------------------------------------------------------------------
// Agent Output Schemas
// ---------------------------------------------------------------------------

export interface AgentArgument {
  claim: string;
  evidence: string;
  confidence: Confidence;
  affected_components: string[];
}

export interface CritiquePoint {
  target_agent: string;
  target_claim_summary: string;
  rebuttal: string;
}

export interface DebaterOutput {
  agent_id: AgentRole;
  round_number: number;
  proposed_architecture: string;
  primary_tradeoff: string;
  arguments: AgentArgument[];
  critique_of_opponents: CritiquePoint[];
  concessions: string[];
}

// ---------------------------------------------------------------------------
// Judge Output Schemas
// ---------------------------------------------------------------------------

export interface TradeOffEntry {
  decision: string;
  cost_impact: string;
  security_impact: string;
  scalability_impact: string;
  risk_severity: Severity;
  pareto_dominant: boolean;
  cost_score?: number;
  security_score?: number;
  scalability_score?: number;
}

export interface Mitigation {
  decision_ref: string;
  action: string;
  priority: Severity;
  owner_suggestion: string;
}

export interface JudgeOutput {
  recommended_architecture: string;
  trade_off_matrix: TradeOffEntry[];
  sacrificed_metrics: string[];
  mandatory_mitigations: Mitigation[];
  consensus_points: string[];
  unresolved_tensions: string[];
  debate_summary: string;
}

// ---------------------------------------------------------------------------
// Response Schemas
// ---------------------------------------------------------------------------

export interface DebateTranscriptEntry {
  agent_id: string;
  round_number: number;
  content: string;
  is_valid: boolean;
}

export interface DebateResponse {
  status: "completed" | "error";
  total_rounds: number;
  transcript: DebateTranscriptEntry[];
  final_matrix: JudgeOutput | null;
  error: string | null;
}

// ---------------------------------------------------------------------------
// SSE Stream Event
// ---------------------------------------------------------------------------

export interface DebateStreamEvent {
  event_type: StreamEventType;
  node_name: string | null;
  round_number: number | null;
  data: Record<string, unknown>;
}

// ---------------------------------------------------------------------------
// UI State
// ---------------------------------------------------------------------------

export type NodeStatus = "idle" | "active" | "completed" | "error";

export interface AgentNodeState {
  role: AgentRole;
  status: NodeStatus;
  label: string;
}

export interface DebateUIState {
  phase: "idle" | "running" | "completed" | "error";
  currentRound: number;
  maxRounds: number;
  startedAt: number | null;
  elapsedMs: number;
  nodes: AgentNodeState[];
  transcript: DebateTranscriptEntry[];
  finalMatrix: JudgeOutput | null;
  error: string | null;
}
