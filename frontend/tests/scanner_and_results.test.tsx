import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "@/context/ThemeContext";
import { AuthProvider } from "@/context/AuthContext";
import { ScannerPage } from "@/pages/ScannerPage";
import { AnalysisResultPage } from "@/pages/AnalysisResultPage";
import { apiClient } from "@/services/api";
import type { ScanResult } from "@/types/api";

vi.mock("@/services/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/services/api")>();
  return {
    ...actual,
    apiClient: {
      ...actual.apiClient,
      get: vi.fn(),
      post: vi.fn(),
      patch: vi.fn(),
      delete: vi.fn(),
    },
  };
});

const MOCK_USER = {
  id: "u1",
  name: "Test User",
  email: "test@example.com",
  role: "user",
  is_active: true,
  created_at: new Date().toISOString(),
  preferences: {
    theme: "dark" as const,
    language: "en" as const,
    save_scan_history: false,
    allow_external_ai: false,
    retention_days: 30,
  },
};

const MOCK_RESULT: ScanResult = {
  id: "scan-123",
  saved: true,
  scan_type: "text",
  sanitized_input: "URGENT: Your SBI KYC expired. Share OTP now.",
  risk_score: 86,
  risk_level: "high",
  scam_category: "fake_kyc",
  ml_prediction: { available: true, score: 88 },
  components: {
    ml_score: 88,
    rule_score: 84,
    ai_score: null,
    url_score: null,
    effective_weights: { ml: 0.6154, rule: 0.3846 },
    available_components: ["ml", "rule"],
    missing_components: ["ai"],
    analysis_coverage: 0.65,
    classification_reason: "Heuristic blend escalated due to critical OTP indicator.",
  },
  red_flags: [
    {
      type: "otp_request",
      evidence: "Share OTP",
      severity: "critical",
      source: "rule_engine",
      description: "Requests sensitive OTP.",
    },
  ],
  highlighted_phrases: ["Share OTP"],
  explanation: "Detected fake KYC pressure and OTP theft attempt.",
  recommended_actions: ["Do not share OTP."],
  available_evidence: ["Local ML model predicted scam_or_spam."],
  limitations: ["Gemini unavailable."],
  url_reputation: null,
  ocr_metadata: null,
  qr_payload: null,
  degraded_modes: ["gemini_consent_not_granted"],
  model_version: "fraudlens-tfidf-v1.0.0",
  created_at: new Date().toISOString(),
};

describe("Scanner & Analysis Result Views", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(apiClient.post).mockImplementation(async (url) => {
      if (url === "/auth/refresh") {
        return { data: { access_token: "tok", token_type: "bearer", expires_in: 900, user: MOCK_USER } };
      }
      if (url === "/scan/text") {
        return { data: MOCK_RESULT };
      }
      throw new Error(`Unexpected POST ${url}`);
    });
  });

  it("switches scanner tabs, loads sample scam, submits scan, and renders result page", async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });

    render(
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={["/scanner"]}>
              <Routes>
                <Route path="/scanner" element={<ScannerPage />} />
                <Route path="/scans/:scanId" element={<AnalysisResultPage />} />
              </Routes>
            </MemoryRouter>
          </AuthProvider>
        </ThemeProvider>
      </QueryClientProvider>
    );

    await waitFor(() => expect(screen.getByText(/Universal Scam Scanner/i)).toBeInTheDocument());

    // Switch to Email tab and back to Text tab
    await user.click(screen.getByRole("tab", { name: /Email/i }));
    expect(screen.getByLabelText(/Email Body/i)).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Text & SMS/i }));
    await user.click(screen.getByRole("button", { name: /Sample Scam/i }));

    await user.click(screen.getByRole("button", { name: /Run FraudLens Analysis/i }));

    await waitFor(() => {
      expect(screen.getByText(/Analysis Report/i)).toBeInTheDocument();
      expect(screen.getByText("86")).toBeInTheDocument();
      expect(screen.getByText(/Detected fake KYC pressure/i)).toBeInTheDocument();
      expect(screen.getByText(/Degraded Mode Notice/i)).toBeInTheDocument();
    });
  });
});
