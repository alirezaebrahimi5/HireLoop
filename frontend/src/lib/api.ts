import type {
  AdverseImpactReport,
  AiSettings,
  AiSettingsUpdate,
  AnalyticsOverview,
  AnswerResult,
  Appeal,
  AuditEntry,
  BillingUsage,
  ProviderTestResult,
  CandidateRanking,
  CheckoutResponse,
  IntegrationStatus,
  Interview,
  Job,
  JobListPage,
  JobSummary,
  JobTemplate,
  MeetLobby,
  Organization,
  OutcomePayload,
  Paginated,
  PassportIssued,
  PassportPublic,
  PipelineCandidatePage,
  PipelineSummary,
  Plan,
  RecruiterConfig,
  RoiMetrics,
  RubricCriterion,
  TokenResponse,
  UserOut,
  ValidityReport,
} from "./types";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "http://localhost:8000/api";

const TOKEN_KEY = "hireloop_token";
const REFRESH_KEY = "hireloop_refresh";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

function getRefresh(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(REFRESH_KEY);
}

export function getRefreshToken(): string | null {
  return getRefresh();
}

export function setTokens(access: string, refresh: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(TOKEN_KEY, access);
  window.localStorage.setItem(REFRESH_KEY, refresh);
}

/** Clears tokens. (Kept named `setToken` for call sites that log out with `null`.) */
export function setToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(TOKEN_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(REFRESH_KEY);
  }
}

async function tryRefresh(): Promise<boolean> {
  const refresh = getRefresh();
  if (!refresh) return false;
  const res = await fetch(`${BASE_URL}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refresh }),
  });
  if (!res.ok) {
    setToken(null);
    return false;
  }
  const body = await res.json();
  setTokens(body.access_token, body.refresh_token);
  return true;
}

class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit, _retried = false): Promise<T> {
  const token = getToken();
  const res = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });
  // Transparently refresh once on an expired access token.
  if (res.status === 401 && !_retried && token && !path.startsWith("/auth/")) {
    if (await tryRefresh()) return request<T>(path, init, true);
  }
  if (res.status === 204) return undefined as T;
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* keep statusText */
    }
    throw new ApiError(detail, res.status);
  }
  return res.json() as Promise<T>;
}

export interface JobCreateInput {
  title: string;
  description: string;
  vertical: string;
  threshold: number;
  rubric: RubricCriterion[];
}

export const api = {
  baseUrl: BASE_URL,

  // Auth
  register: (name: string, email: string, password: string) =>
    request<TokenResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    }),
  login: (email: string, password: string) =>
    request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<UserOut>("/auth/me"),
  logout: () => {
    const refresh = getRefresh();
    return request<void>("/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refresh }),
    });
  },

  orgMe: () => request<Organization>("/org/me"),
  billingPlans: () => request<Plan[]>("/billing/plans"),
  billingUsage: () => request<BillingUsage>("/billing/usage"),
  upgradePlan: (plan_code: string) =>
    request<BillingUsage>("/billing/upgrade", {
      method: "POST",
      body: JSON.stringify({ plan_code }),
    }),
  checkout: (plan_code: string) =>
    request<CheckoutResponse>("/billing/checkout", {
      method: "POST",
      body: JSON.stringify({ plan_code }),
    }),
  listIntegrations: () => request<IntegrationStatus[]>("/integrations"),
  oauthAuthorize: (provider: string) =>
    request<{ authorize_url: string }>(`/integrations/${provider}/authorize`),
  mockConnect: (provider: string) =>
    request<IntegrationStatus>(`/integrations/${provider}/mock-connect`, { method: "POST" }),
  disconnectIntegration: (provider: string) =>
    request<void>(`/integrations/${provider}`, { method: "DELETE" }),

  analyticsOverview: () => request<AnalyticsOverview>("/analytics/overview"),
  analyticsRoi: () => request<RoiMetrics>("/analytics/roi"),

  jobTemplates: () => request<JobTemplate[]>("/jobs/templates"),
  createJobFromTemplate: (templateId: string) =>
    request<Job>(`/jobs/from-template/${templateId}`, { method: "POST" }),

  exportPrivacyData: async (): Promise<string> => {
    const token = getToken();
    const res = await fetch(`${BASE_URL}/privacy/export`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    });
    if (!res.ok) throw new ApiError("Could not export data", res.status);
    return JSON.stringify(await res.json(), null, 2);
  },
  eraseCandidate: (email: string) =>
    request<{ deleted: number; email: string }>("/privacy/erase", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),

  pipelineSummary: () => request<PipelineSummary>("/recruiter/pipeline/summary"),
  pipelineCandidates: (params?: {
    page?: number;
    pageSize?: number;
    jobId?: number;
    status?: "in_progress" | "completed";
    recommendation?: "advance" | "review" | "reject";
    needsAction?: boolean;
    integrityFlagged?: boolean;
    q?: string;
  }) => {
    const sp = new URLSearchParams();
    sp.set("page", String(params?.page ?? 1));
    sp.set("page_size", String(params?.pageSize ?? 20));
    if (params?.jobId) sp.set("job_id", String(params.jobId));
    if (params?.status) sp.set("status", params.status);
    if (params?.recommendation) sp.set("recommendation", params.recommendation);
    if (params?.needsAction) sp.set("needs_action", "true");
    if (params?.integrityFlagged) sp.set("integrity_flagged", "true");
    if (params?.q) sp.set("q", params.q);
    return request<PipelineCandidatePage>(`/recruiter/pipeline/candidates?${sp}`);
  },

  // Jobs (recruiter)
  listJobs: (page = 1, pageSize = 12) =>
    request<JobListPage>(`/jobs?page=${page}&page_size=${pageSize}`),
  getJob: (id: number) => request<Job>(`/jobs/${id}`),
  createJob: (input: JobCreateInput) =>
    request<Job>("/jobs", { method: "POST", body: JSON.stringify(input) }),
  rankedCandidates: (jobId: number, page = 1, pageSize = 10) =>
    request<Paginated<CandidateRanking>>(
      `/jobs/${jobId}/candidates?page=${page}&page_size=${pageSize}`,
    ),
  adverseImpact: (jobId: number) => request<AdverseImpactReport>(`/jobs/${jobId}/adverse-impact`),
  validity: (jobId: number) => request<ValidityReport>(`/jobs/${jobId}/validity`),
  startInterview: (
    jobId: number,
    candidate_name: string,
    candidate_email: string,
    resume_text?: string | null,
    autonomous = true,
  ) =>
    request<Interview>(`/jobs/${jobId}/interviews`, {
      method: "POST",
      body: JSON.stringify({
        candidate_name,
        candidate_email,
        resume_text: resume_text || null,
        autonomous,
      }),
    }),

  // Interviews
  getInterview: (id: number) => request<Interview>(`/interviews/${id}`),
  consent: (id: number) =>
    request<Interview>(`/interviews/${id}/consent`, {
      method: "POST",
      body: JSON.stringify({ ai_disclosure_ack: true, data_consent: true }),
    }),
  answer: (
    id: number,
    answer: string,
    source: "chat" | "speech" = "chat",
    proctor_events?: Array<{ type: string; detail: string; severity?: string }>,
  ) =>
    request<AnswerResult>(`/interviews/${id}/answer`, {
      method: "POST",
      body: JSON.stringify({ answer, source, proctor_events: proctor_events ?? null }),
    }),
  decision: (id: number, decision: string, note?: string) =>
    request<Interview>(`/interviews/${id}/decision`, {
      method: "POST",
      body: JSON.stringify({ decision, note }),
    }),
  appeal: (id: number, reason: string) =>
    request<Appeal>(`/interviews/${id}/appeal`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),
  submitDemographics: (id: number, attributes: Record<string, string>) =>
    request<void>(`/interviews/${id}/demographics`, {
      method: "POST",
      body: JSON.stringify({ consent: true, attributes }),
    }),
  audit: (id: number) => request<AuditEntry[]>(`/interviews/${id}/audit`),
  recordOutcome: (id: number, payload: OutcomePayload) =>
    request<unknown>(`/interviews/${id}/outcome`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  issuePassport: (id: number) =>
    request<PassportIssued>(`/interviews/${id}/passport`, { method: "POST" }),
  verifyPassport: (token: string) => request<PassportPublic>(`/passport/${token}`),
  exportToAts: (id: number) =>
    request<{ status: string; provider: string }>(`/interviews/${id}/export-to-ats`, {
      method: "POST",
    }),
  calendarIcsUrl: (id: number) => `${BASE_URL}/interviews/${id}/calendar.ics`,
  meetLobby: (roomId: string) => request<MeetLobby>(`/meet/${roomId}`),
  // AI provider settings + key tests
  getAiSettings: () => request<AiSettings>("/settings/ai"),
  updateAiSettings: (payload: AiSettingsUpdate) =>
    request<AiSettings>("/settings/ai", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  testAiProvider: (provider: string) =>
    request<ProviderTestResult>("/settings/ai/test", {
      method: "POST",
      body: JSON.stringify({ provider }),
    }),

  recruiterConfig: () => request<RecruiterConfig>("/recruiter-media/config"),
  recruiterSpeak: async (text: string): Promise<Blob> => {
    const res = await fetch(`${BASE_URL}/recruiter-media/speak`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
      cache: "no-store",
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new ApiError(
        typeof body.detail === "string" ? body.detail : "Recruiter voice unavailable",
        res.status,
      );
    }
    return res.blob();
  },
  recruiterSpeakVideo: async (text: string): Promise<Blob> => {
    const res = await fetch(`${BASE_URL}/recruiter-media/speak-video`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
      cache: "no-store",
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new ApiError(
        typeof body.detail === "string" ? body.detail : "Lip-sync video unavailable",
        res.status,
      );
    }
    return res.blob();
  },
  recruiterTranscribe: async (audio: Blob): Promise<string> => {
    const form = new FormData();
    const ext = audio.type.includes("wav") ? "wav" : audio.type.includes("ogg") ? "ogg" : "webm";
    form.append("audio", audio, `answer.${ext}`);
    const res = await fetch(`${BASE_URL}/recruiter-media/transcribe`, {
      method: "POST",
      body: form,
      cache: "no-store",
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new ApiError(
        typeof body.detail === "string" ? body.detail : "Transcription unavailable",
        res.status,
      );
    }
    const data = (await res.json()) as { text?: string };
    return data.text ?? "";
  },
  exportCsv: async (jobId: number): Promise<string> => {
    const token = getToken();
    const res = await fetch(`${BASE_URL}/jobs/${jobId}/export`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    });
    if (!res.ok) throw new ApiError("Could not export candidates", res.status);
    return res.text();
  },

  // Appeals (recruiter)
  listAppeals: (status?: "open" | "resolved") =>
    request<Appeal[]>(`/appeals${status ? `?status=${status}` : ""}`),
  resolveAppeal: (id: number, resolution_note: string) =>
    request<Appeal>(`/appeals/${id}/resolve`, {
      method: "POST",
      body: JSON.stringify({ resolution_note }),
    }),

  // Reports require auth, so fetch with the token rather than linking directly.
  fetchReport: async (id: number, format: "json" | "markdown"): Promise<string> => {
    const token = getToken();
    const res = await fetch(`${BASE_URL}/interviews/${id}/report?format=${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    });
    if (!res.ok) throw new ApiError("Could not load report", res.status);
    return format === "json"
      ? JSON.stringify(await res.json(), null, 2)
      : res.text();
  },
};

export { ApiError };
