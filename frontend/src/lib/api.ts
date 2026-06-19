import { getToken } from "./auth";
import { STATE_CHANGING_METHODS, readCsrfToken } from "./csrf";

const BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

type Json = Record<string, unknown>;

async function request<T>(
  path: string,
  init: RequestInit & { auth?: boolean } = {}
): Promise<T> {
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }
  // 1) Bearer 토큰 (legacy localStorage) 도 우선 적용 — 점진 마이그레이션
  if (init.auth) {
    const tok = getToken();
    if (tok) headers.set("Authorization", `Bearer ${tok}`);
  }
  // 2) CSRF — state-changing 요청에 cookie의 csrf 토큰을 헤더로 echo (double-submit)
  const method = (init.method || "GET").toUpperCase();
  if (STATE_CHANGING_METHODS.has(method) && !headers.has("X-CSRF-Token")) {
    const csrf = readCsrfToken();
    if (csrf) headers.set("X-CSRF-Token", csrf);
  }
  // 3) cookie 자동 전송 (cookie 인증 + 크로스도메인)
  const res = await fetch(`${BASE}${path}`, {
    credentials: "include",
    ...init,
    headers,
  });
  if (!res.ok) {
    let detail: unknown = undefined;
    try { detail = await res.json(); } catch {}
    throw new Error(
      `${res.status} ${res.statusText}` +
      (detail ? `: ${JSON.stringify(detail)}` : "")
    );
  }
  if (res.status === 204) return undefined as unknown as T;
  return res.json() as Promise<T>;
}

// ── Auth ──────────────────────────────────────────────────────
export interface UserOut {
  id: number; email: string; role: string;
  display_name: string | null;
  student_id_hashed: string | null;
  grade: number | null; school_code: string | null;
}
export interface TokenResponse {
  access_token: string; token_type: string; expires_at: string; user: UserOut;
}
export const api = {
  login: (email: string, password: string) =>
    request<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  me: () => request<UserOut>("/auth/me", { auth: true }),

  // ── CheckIn ──────────────────────────────────────────────────
  submitCheckin: (body: Json) =>
    request<CheckInSubmitResponse>("/checkin/submit", { method: "POST", body: JSON.stringify(body) }),
  checkinHistory: (sid: string, days = 30) =>
    request<CheckInOut[]>(`/checkin/student/${encodeURIComponent(sid)}?days=${days}`),
  checkinSummary: (sid: string, days = 7) =>
    request<CheckInSummaryOut>(`/checkin/student/${encodeURIComponent(sid)}/summary?days=${days}`),

  // ── Activities ───────────────────────────────────────────────
  listActivities: (track?: string) =>
    request<ActivityOut[]>(`/activities${track ? `?track=${track}` : ""}`),
  getActivity: (code: string) => request<ActivityOut>(`/activities/${encodeURIComponent(code)}`),
  completeActivity: (code: string, body: Json) =>
    request<ActivityCompletionOut>(`/activities/${encodeURIComponent(code)}/complete`, {
      method: "POST", body: JSON.stringify(body),
    }),

  // ── Resources ────────────────────────────────────────────────
  listResources: () => request<CrisisResource[]>("/resources"),
  resourceBundle: (key: string) => request<CrisisResource[]>(`/resources/bundle/${key}`),

  // ── Audit (teacher dashboard MVP) ────────────────────────────
  recentEscalations: () =>
    request<AuditEventOut[]>("/audit/events?event_type=escalation_case_opened"),

  // ── Chat ─────────────────────────────────────────────────────
  sendMessage: (body: { student_id_hashed: string; content: string; conversation_id?: number | null }) =>
    request<ChatSendResponse>("/chat/messages", { method: "POST", body: JSON.stringify(body) }),
  conversationMessages: (cid: number) =>
    request<ChatMessageOut[]>(`/chat/conversations/${cid}/messages`),
  listConversations: (sid: string) =>
    request<ChatConversationOut[]>(`/chat/conversations?student_id_hashed=${encodeURIComponent(sid)}`),
};

// ── Types ──────────────────────────────────────────────────────
export interface CheckInOut {
  id: number; student_id_hashed: string; timestamp: string;
  happiness: number; sadness: number; anger: number; stress: number; worry: number; academic_anxiety: number;
  free_text: string | null; derived_tags: string[]; risk_event_id: number | null;
}
export interface RiskOut {
  level: string; score: number; categories: Record<string, number>;
  matched_terms: string[]; explanations: string[]; layer: string;
}
export interface CheckInSubmitResponse {
  checkin: CheckInOut; risk: RiskOut | null;
  decision: { tier: string; student_actions: string[]; resources: CrisisResource[]; requires_safety_plan: boolean } | null;
  notifications: Array<{ audience: string; channel: string; urgency: string; payload: Record<string, string> }>;
}
export interface CheckInSummaryOut {
  days: number; count: number;
  averages: Record<string, number>; max: Record<string, number>;
  chronic_stress: boolean; latest_at: string | null;
}
export interface ActivityStep { seconds: number; text: string; }
export interface ActivityOut {
  code: string; title: string; track: string; duration_sec: number;
  description: string; steps: ActivityStep[]; tags: string[]; age_band: string;
}
export interface ActivityCompletionOut {
  id: number; student_id_hashed: string; activity_code: string;
  started_at: string; completed_at: string; duration_sec: number | null;
  pre_suds: number | null; post_suds: number | null; suds_delta: number | null; note: string | null;
}
export interface CrisisResource {
  code: string; name: string; phone: string; hours: string; operator: string;
  tier: string; description: string; chat_url: string | null; web_url: string | null; tags: string[];
}
export interface AuditEventOut {
  id: number; timestamp: string; event_type: string; actor: string;
  subject_ref: string | null; payload_json: string;
}

export interface ChatMessageOut {
  id: number; conversation_id: number; role: string; content: string;
  created_at: string; risk_level: string | null; was_canned_crisis: boolean;
  llm_provider: string | null; llm_model: string | null;
}
export interface ChatConversationOut {
  id: number; student_id_hashed: string;
  started_at: string; last_message_at: string; closed_at: string | null;
}
export interface ChatSendResponse {
  conversation_id: number;
  assistant: ChatMessageOut;
  user_message_id: number;
  risk: RiskOut;
  decision: { tier: string; student_actions: string[]; resources: CrisisResource[]; requires_safety_plan: boolean } | null;
  notifications: Array<{ audience: string; channel: string; urgency: string; payload: Record<string, string> }>;
  was_canned_crisis: boolean;
  script_id: string | null;
}
