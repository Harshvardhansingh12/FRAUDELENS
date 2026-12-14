import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider, useTheme } from "@/context/ThemeContext";
import { AuthProvider } from "@/context/AuthContext";
import { HistoryPage } from "@/pages/HistoryPage";
import { apiClient } from "@/services/api";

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

function ThemeToggleProbe() {
  const { theme, toggleTheme } = useTheme();
  return (
    <button type="button" onClick={toggleTheme}>
      Theme: {theme}
    </button>
  );
}

describe("History Filtering & Theme Switching", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(apiClient.post).mockRejectedValue(new Error("No session"));
    vi.mocked(apiClient.get).mockResolvedValue({
      data: {
        items: [
          {
            id: "s1",
            saved: true,
            scan_type: "text",
            sanitized_input: "Fake KYC suspension notice",
            risk_score: 88,
            risk_level: "high",
            scam_category: "fake_kyc",
            ml_prediction: null,
            components: {
              ml_score: 85,
              rule_score: 90,
              ai_score: null,
              url_score: null,
              effective_weights: { ml: 0.6, rule: 0.4 },
              available_components: ["ml", "rule"],
              missing_components: ["ai"],
              analysis_coverage: 0.65,
              classification_reason: "High risk",
            },
            red_flags: [],
            highlighted_phrases: [],
            explanation: "Fake KYC",
            recommended_actions: [],
            available_evidence: [],
            limitations: [],
            url_reputation: null,
            ocr_metadata: null,
            qr_payload: null,
            degraded_modes: [],
            model_version: "v1",
            created_at: new Date().toISOString(),
          },
        ],
        total: 1,
        page: 1,
        page_size: 10,
        total_pages: 1,
      },
    });
  });

  it("filters scan history by risk level and search query", async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });

    render(
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <AuthProvider>
            <MemoryRouter>
              <HistoryPage />
            </MemoryRouter>
          </AuthProvider>
        </ThemeProvider>
      </QueryClientProvider>
    );

    expect(await screen.findByText(/Fake KYC suspension notice/i)).toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText(/Filter by risk level/i), "high");
    await user.type(screen.getByLabelText(/Search scans/i), "KYC");

    await waitFor(() => {
      const calls = vi.mocked(apiClient.get).mock.calls.map((c) => c[0]);
      expect(calls.some((url) => url.includes("risk_level=high") && url.includes("search=KYC"))).toBe(true);
    });
  });

  it("toggles dark and light mode classes on document root", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <ThemeToggleProbe />
      </ThemeProvider>
    );

    const btn = screen.getByRole("button", { name: /Theme:/i });
    expect(btn).toHaveTextContent("Theme: dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);

    await user.click(btn);
    expect(btn).toHaveTextContent("Theme: light");
    expect(document.documentElement.classList.contains("dark")).toBe(false);
  });
});
