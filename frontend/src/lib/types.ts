export interface RecruiterConfig {
  name: string;
  mode: "did" | "lipsync" | "gemini" | "openai" | "elevenlabs" | "browser";
  portrait_url: string;
  tts_available: boolean;
  lipsync_available?: boolean;
  did: { agent_id: string; client_key: string } | null;
}

export interface KeyStatus {
  set: boolean;
  masked: string | null;
}

export interface AiSettings {
  ai_provider: string;
  gemini_model: string;
  openai_model: string;
  elevenlabs_voice_id: string;
  did_tts_voice: string;
  recruiter_avatar: string;
  recruiter_tts_provider: string;
  gemini_api_key: KeyStatus;
  openai_api_key: KeyStatus;
  elevenlabs_api_key: KeyStatus;
  did_api_key: KeyStatus;
}

export interface AiSettingsUpdate {
  ai_provider?: string;
  gemini_api_key?: string;
  gemini_model?: string;
  openai_api_key?: string;
  openai_model?: string;
  elevenlabs_api_key?: string;
  elevenlabs_voice_id?: string;
  did_api_key?: string;
  did_tts_voice?: string;
  recruiter_avatar?: string;
  recruiter_tts_provider?: string;
}

export interface ProviderTestResult {
  provider: string;
  ok: boolean;
  detail: string;
}

export interface MeetLobby {
  room_id: string;
  interview_id: number;
  job_title: string;
  candidate_name: string;
  status: string;
  consent_acknowledged: boolean;
  meeting_url: string;
  join_path: string;
}

export interface RubricCriterion {
  name: string;
  weight: number;
  question: string;
  skill_type?: "technical" | "soft" | null;
}

export interface Job {
  id: number;
  title: string;
  description: string;
  vertical: string;
  rubric: RubricCriterion[];
  threshold: number;
  created_at: string;
}

export interface JobSummary {
  id: number;
  title: string;
  vertical: string;
  threshold: number;
  created_at: string;
  candidate_count: number;
}

export interface Message {
  role: "ai" | "candidate";
  content: string;
  criterion: string | null;
  source?: "chat" | "speech" | "system";
  order: number;
}

export interface VideoSession {
  mode: string;
  room_id: string;
  meeting_url?: string | null;
  daily_room_url?: string | null;
  daily_room_name?: string | null;
  started_at?: string | null;
  screen_shared: boolean;
  screen_analysis_enabled: boolean;
  utterance_count: number;
  proctor_events: Array<{ type: string; detail?: string; at?: string; severity?: string }>;
  agent?: {
    status?: string;
    invite_sent_at?: string;
    meet_url?: string;
    recommendation?: string;
    overall_score?: number;
  } | null;
}

export interface CriterionScore {
  name: string;
  weight: number;
  score: number;
  reasoning: string;
  skill_type?: string | null;
}

export interface IntegrityFlag {
  code: string;
  severity: string;
  message: string;
  evidence: string;
}

export interface IntegrityReport {
  score: number;
  risk_level: string;
  flags: IntegrityFlag[];
  summary: string;
  video_proctoring?: boolean;
}

export type Recommendation = "advance" | "review" | "reject";

export interface Interview {
  id: number;
  job_id: number;
  candidate_id: number;
  status: "in_progress" | "completed";
  current_index: number;
  overall_score: number | null;
  technical_score: number | null;
  soft_score: number | null;
  recommendation: Recommendation | null;
  summary: string | null;
  criteria_scores: CriterionScore[] | null;
  integrity_score: number | null;
  integrity_report: IntegrityReport | null;
  video_session: VideoSession | null;
  scheduled_at: string | null;
  meeting_link: string | null;
  consent_acknowledged: boolean;
  consented_at: string | null;
  final_decision: FinalDecision | null;
  decided_by: string | null;
  decided_at: string | null;
  created_at: string;
  completed_at: string | null;
  messages: Message[];
}

export interface AnswerResult {
  interview_id: number;
  status: string;
  completed: boolean;
  next_question: string | null;
  next_criterion: string | null;
  result: Interview | null;
}

export interface CandidateRanking {
  interview_id: number;
  candidate_id: number;
  candidate_name: string;
  candidate_email: string;
  status: string;
  overall_score: number | null;
  technical_score: number | null;
  soft_score: number | null;
  integrity_score: number | null;
  recommendation: Recommendation | null;
  final_decision: FinalDecision | null;
  scheduled_at: string | null;
}

export type FinalDecision = "advanced" | "rejected" | "on_hold";

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserOut {
  id: number;
  name: string;
  email: string;
  role: string;
  created_at: string;
}

export interface Appeal {
  id: number;
  interview_id: number;
  reason: string;
  status: "open" | "resolved";
  resolution_note: string | null;
  resolved_by: string | null;
  created_at: string;
  resolved_at: string | null;
}

export interface AuditEntry {
  id: number;
  interview_id: number | null;
  actor: string;
  action: string;
  detail: Record<string, unknown> | null;
  created_at: string;
}

export interface AdverseImpactGroup {
  group: string;
  total: number;
  advanced: number;
  selection_rate: number;
  impact_ratio: number | null;
  adverse: boolean;
  low_confidence: boolean;
}

export interface AdverseImpactAttribute {
  attribute: string;
  groups: AdverseImpactGroup[];
  reference_group: string | null;
  has_adverse_impact: boolean;
}

export interface AdverseImpactReport {
  job_id: number;
  sample_size: number;
  rule: string;
  attributes: AdverseImpactAttribute[];
}

export interface ValidityCriterion {
  name: string;
  correlation: number | null;
  interpretation: string;
  n: number;
}

export interface ValidityReport {
  job_id: number;
  sample_size: number;
  sufficient: boolean;
  overall_correlation: number | null;
  interpretation: string;
  criteria: ValidityCriterion[];
  note: string;
}

export interface OutcomePayload {
  hired: boolean;
  performance_rating: number | null;
  retained_90d: boolean | null;
  notes: string | null;
}

export interface PassportIssued {
  token: string;
  candidate_name: string;
  candidate_email: string;
  job_title: string;
  overall_score: number;
  recommendation: Recommendation | null;
  criteria_scores: CriterionScore[] | null;
  issued_at: string;
  share_url: string;
}

export interface PassportPublic {
  candidate_name: string;
  job_title: string;
  overall_score: number;
  recommendation: Recommendation | null;
  criteria_scores: CriterionScore[] | null;
  issued_at: string;
  verified: boolean;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface JobListPage extends Paginated<JobSummary> {
  total_candidates: number;
}

export interface Organization {
  id: number;
  name: string;
  slug: string;
  role: string;
  created_at: string;
}

export interface Plan {
  code: string;
  name: string;
  price_cents: number;
  max_jobs: number;
  max_interviews_per_month: number;
  features: string[];
}

export interface BillingUsage {
  plan_code: string;
  plan_name: string;
  status: string;
  jobs_used: number;
  jobs_limit: number;
  interviews_used_this_month: number;
  interviews_limit: number;
}

export interface CheckoutResponse {
  mode: string;
  checkout_url: string;
  session_id?: string | null;
}

export interface RoiMetrics {
  completed_interviews: number;
  advanced_candidates: number;
  in_progress: number;
  advance_rate_pct: number;
  estimated_hours_saved: number;
  minutes_per_manual_screen: number;
  estimated_cost_per_screen_usd: number | null;
  headline: string;
}

export interface JobTemplate {
  id: string;
  title: string;
  vertical: string;
  threshold: number;
  description: string;
  criteria_count: number;
}

export interface IntegrationStatus {
  provider: string;
  status: string;
  connected_at: string | null;
  oauth_available: boolean;
}

export interface AnalyticsSummary {
  jobs: number;
  interviews: number;
  completed: number;
  in_progress: number;
  avg_score: number | null;
  outcomes_recorded: number;
  demographics_captured: number;
  passports_issued: number;
  open_appeals: number;
  jobs_with_adverse_impact: number;
  avg_validity_correlation: number | null;
}

export interface RecommendationFunnel {
  advance: number;
  review: number;
  reject: number;
}

export interface JobAnalyticsRow {
  job_id: number;
  title: string;
  vertical: string;
  candidate_count: number;
  avg_score: number | null;
  validity_correlation: number | null;
  validity_sufficient: boolean;
  has_adverse_impact: boolean;
}

export interface AnalyticsOverview {
  ai_provider: string;
  ai_mode: string;
  summary: AnalyticsSummary;
  funnel: RecommendationFunnel;
  jobs: JobAnalyticsRow[];
}

export interface PipelineSummary {
  in_progress: number;
  needs_decision: number;
  open_appeals: number;
  integrity_review: number;
  scheduled_this_week: number;
  advance_ready: number;
}

export interface PipelineCandidate {
  interview_id: number;
  job_id: number;
  job_title: string;
  candidate_name: string;
  candidate_email: string;
  status: string;
  recommendation: Recommendation | null;
  overall_score: number | null;
  technical_score: number | null;
  soft_score: number | null;
  integrity_score: number | null;
  final_decision: FinalDecision | null;
  agent_status: string | null;
  meeting_link: string | null;
  scheduled_at: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface PipelineCandidatePage extends Paginated<PipelineCandidate> {
  summary: PipelineSummary;
}
