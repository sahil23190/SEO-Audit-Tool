import { supabase } from "@/lib/supabaseClient";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type AuditStatus =
  | "pending"
  | "crawling"
  | "analyzing"
  | "generating_report"
  | "completed"
  | "failed";

export interface Audit {
  id: string;
  url: string;
  status: AuditStatus;
  progress: number;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  user_id: string | null;
  requested_categories: string[];
}

export interface AuditListItem extends Audit {
  score: number | null;
  grade: string | null;
}

// A category not in this audit's requested scope (see the "Choose scope"
// picker) comes back null -- not the same as scoring 0.
export interface SeoScore {
  overall_score: number;
  grade: string;
  technical_score: number | null;
  onpage_score: number | null;
  performance_score: number | null;
  content_score: number | null;
  geo_aeo_score: number | null;
  security_score: number | null;
  schema_score: number | null;
}

// Every audit_* module in the backend (app/services/*.py) returns this
// shape plus section-specific detail fields -- see docs/ARCHITECTURE.md
// "Audit module output contract".
export interface SectionResult {
  score: number;
  issues: string[];
  passed: string[];
  [key: string]: unknown;
}

export interface FixItem {
  issue: string;
  explanation: string;
  fix: string;
  estimated_impact: string;
}

export interface RoadmapItem {
  task: string;
  impact: string;
  difficulty: string;
  expected_result: string;
}

export interface AiRecommendations {
  summary: string;
  high_priority: FixItem[];
  medium_priority: FixItem[];
  low_priority: FixItem[];
  roadmap_30_day: RoadmapItem[];
  roadmap_60_day: RoadmapItem[];
  roadmap_90_day: RoadmapItem[];
  skipped: boolean;
  reason: string | null;
}

export type SectionKey =
  | "technical" | "onpage" | "content" | "schema" | "security" | "mobile" | "performance" | "geo_aeo";

export interface AuditResultsOut {
  audit_id: string;
  sections: { section: string; data: SectionResult | AiRecommendations }[];
  score: SeoScore | null;
}

export interface ReportOut {
  audit_id: string;
  pdf_url: string;
  file_size_bytes: number | null;
  generated_at: string;
}

export async function apiFetch(path: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers);
  headers.set("Content-Type", "application/json");
  // getSession() reads from the SDK's in-memory/localStorage cache and only
  // round-trips to Supabase when a refresh is actually due, so this adds
  // negligible latency to the existing anonymous flow. Audit-taking itself
  // never required a session before and still doesn't -- this just attaches
  // one when it exists.
  const { data: { session } } = await supabase.auth.getSession();
  if (session?.access_token) {
    headers.set("Authorization", `Bearer ${session.access_token}`);
  }
  return fetch(`${API_BASE_URL}${path}`, { ...init, headers });
}

export async function startAudit(url: string, categories: SectionKey[]): Promise<Audit> {
  const response = await apiFetch("/audit", {
    method: "POST",
    body: JSON.stringify({ url, categories }),
  });
  if (!response.ok) {
    throw new Error(`Failed to start audit: ${response.status}`);
  }
  return response.json();
}

export async function getAuditStatus(auditId: string): Promise<{ id: string; status: AuditStatus; progress: number }> {
  const response = await apiFetch(`/audit/${auditId}/status`);
  if (!response.ok) {
    throw new Error(`Failed to fetch audit status: ${response.status}`);
  }
  return response.json();
}

export async function getAudit(auditId: string): Promise<Audit> {
  const response = await apiFetch(`/audit/${auditId}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch audit: ${response.status}`);
  }
  return response.json();
}

export async function getAuditResults(auditId: string): Promise<AuditResultsOut> {
  const response = await apiFetch(`/audit/${auditId}/results`);
  if (!response.ok) {
    throw new Error(`Failed to fetch audit results: ${response.status}`);
  }
  return response.json();
}

/** Requires a signed-in session -- throws (401) if called while logged out. */
export async function listMyAudits(): Promise<AuditListItem[]> {
  const response = await apiFetch("/audits");
  if (!response.ok) {
    throw new Error(`Failed to fetch audits: ${response.status}`);
  }
  const { audits } = await response.json();
  return audits;
}

/** Returns null while the report hasn't been generated yet (backend 409s). */
export async function getAuditPdf(auditId: string): Promise<ReportOut | null> {
  const response = await apiFetch(`/audit/${auditId}/pdf`);
  if (response.status === 409) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`Failed to fetch report: ${response.status}`);
  }
  return response.json();
}
