import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiClient, setAccessToken } from "@/services/api";
import type { AuthTokenResponse, User, UserPreferences } from "@/types/api";
import { useTheme } from "./ThemeContext";

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (name: string, email: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  updatePreferencesState: (prefs: UserPreferences) => void;
  setUserState: (user: User | null) => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const { setTheme } = useTheme();

  const applyUser = useCallback(
    (nextUser: User | null) => {
      setUser(nextUser);
      if (nextUser?.preferences?.theme) {
        setTheme(nextUser.preferences.theme);
      }
    },
    [setTheme]
  );

  const bootstrapSession = useCallback(async () => {
    try {
      const res = await apiClient.post<AuthTokenResponse>("/auth/refresh");
      setAccessToken(res.data.access_token);
      applyUser(res.data.user);
    } catch {
      setAccessToken(null);
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }, [applyUser]);

  useEffect(() => {
    bootstrapSession();
  }, [bootstrapSession]);

  const login = async (email: string, password: string): Promise<User> => {
    const res = await apiClient.post<AuthTokenResponse>("/auth/login", { email, password });
    setAccessToken(res.data.access_token);
    applyUser(res.data.user);
    return res.data.user;
  };

  const register = async (name: string, email: string, password: string): Promise<User> => {
    const res = await apiClient.post<AuthTokenResponse>("/auth/register", { name, email, password });
    setAccessToken(res.data.access_token);
    applyUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    try {
      await apiClient.post("/auth/logout");
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  };

  const refreshUser = async () => {
    const res = await apiClient.get<User>("/auth/me");
    applyUser(res.data);
  };

  const updatePreferencesState = (prefs: UserPreferences) => {
    setUser((prev) => (prev ? { ...prev, preferences: prefs } : null));
    setTheme(prefs.theme);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
        refreshUser,
        updatePreferencesState,
        setUserState: applyUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
