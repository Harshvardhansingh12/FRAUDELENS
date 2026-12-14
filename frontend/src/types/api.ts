export type RiskLevel = "low" | "suspicious" | "high" | "insufficient_evidence";
export type ScanType = "text" | "email" | "url" | "job" | "screenshot" | "payment" | "qr";
export type LanguageCode = "en" | "hi" | "hinglish";
export type ThemeMode = "dark" | "light";

export interface UserPreferences {
  theme: ThemeMode;
  language: LanguageCode;
  save_scan_history: boolean;
  allow_external_ai: boolean;
  retention_days: number;
}

export interface User {
  id: string;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
  preferences: UserPreferences;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface RedFlagItem {
  type: string;
  evidence: string;
  severity: "low" | "medium" | "high" | "critical";
  source: string;
  description: string;
}

export interface ComponentBreakdown {
  ml_score: number | null;
  rule_score: number | null;
  ai_score: number | null;
  url_score: number | null;
  effective_weights: Record<string, number>;
  available_components: string[];
  missing_components: string[];
  analysis_coverage: number;
  classification_reason: string;
}

export interface ScanResult {
  id: string | null;
  saved: boolean;
  scan_type: ScanType;
  sanitized_input: string;
  risk_score: number;
  risk_level: RiskLevel;
  scam_category: string;
  ml_prediction: Record<string, unknown> | null;
  components: ComponentBreakdown;
  red_flags: RedFlagItem[];
  highlighted_phrases: string[];
  explanation: string;
  recommended_actions: string[];
  available_evidence: string[];
  limitations: string[];
  url_reputation: Record<string, unknown> | null;
  ocr_metadata: Record<string, unknown> | null;
  qr_payload: Record<string, unknown> | null;
  degraded_modes: string[];
  model_version: string;
  created_at: string;
}

export interface ScanListResponse {
  items: ScanResult[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface DashboardStats {
  total_scans: number;
  high_risk_scans: number;
  suspicious_scans: number;
  low_risk_scans: number;
  insufficient_evidence_scans: number;
  recent_scans: ScanResult[];
  save_scan_history_enabled: boolean;
}

export interface TrendPoint {
  date: string;
  total: int_or_num;
  high_risk: number;
  suspicious: number;
  low_risk: number;
}

type int_or_num = number;

export interface CategoryPoint {
  category: string;
  count: number;
}

export interface FeedbackCreatePayload {
  reported_label: "confirmed_scam" | "false_positive" | "false_negative" | "uncertain";
  comments?: string;
}
