import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "@/context/ThemeContext";
import { AuthProvider } from "@/context/AuthContext";
import { AppRoutes } from "@/App";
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

function renderWithRouter(initialPath: string) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={[initialPath]}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

describe("Authentication, Form Validation & Protected Routes", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(apiClient.post).mockRejectedValue(new Error("No session"));
  });

  it("redirects unauthenticated user from /dashboard to /login", async () => {
    renderWithRouter("/dashboard");
    await waitFor(() => {
      expect(screen.getByText(/Welcome back/i)).toBeInTheDocument();
    });
  });

  it("validates registration form inputs and password mismatch", async () => {
    const user = userEvent.setup();
    renderWithRouter("/register");
    await waitFor(() => expect(screen.getByText(/Create your account/i)).toBeInTheDocument());

    await user.type(screen.getByLabelText(/Full Name/i), "A");
    await user.type(screen.getByLabelText(/^Email$/i), "bad-email");
    await user.type(screen.getByLabelText(/^Password$/i), "short");
    await user.type(screen.getByLabelText(/Confirm Password/i), "different");
    await user.click(screen.getByRole("button", { name: /Create Account/i }));

    expect(await screen.findByText(/Name must be at least 2 characters/i)).toBeInTheDocument();
    expect(screen.getByText(/Enter a valid email address/i)).toBeInTheDocument();
    expect(screen.getByText(/Password must be at least 8 characters/i)).toBeInTheDocument();
    expect(screen.getByText(/Passwords do not match/i)).toBeInTheDocument();
  });

  it("toggles password visibility on login form", async () => {
    const user = userEvent.setup();
    renderWithRouter("/login");
    await waitFor(() => expect(screen.getByLabelText(/^Password$/i)).toBeInTheDocument());

    const pwdInput = screen.getByLabelText(/^Password$/i) as HTMLInputElement;
    expect(pwdInput.type).toBe("password");

    await user.click(screen.getByRole("button", { name: /Show password/i }));
    expect(pwdInput.type).toBe("text");
  });
});
