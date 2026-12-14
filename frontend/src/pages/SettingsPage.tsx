import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { apiClient, extractApiError } from "@/services/api";
import type { LanguageCode, ThemeMode, User, UserPreferences } from "@/types/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function SettingsPage() {
  const { user, updatePreferencesState, setUserState } = useAuth();
  const navigate = useNavigate();

  const [name, setName] = useState(user?.name || "");
  const [theme, setTheme] = useState<ThemeMode>(user?.preferences?.theme || "dark");
  const [language, setLanguage] = useState<LanguageCode>(user?.preferences?.language || "en");
  const [saveHistory, setSaveHistory] = useState(Boolean(user?.preferences?.save_scan_history));
  const [allowExternalAi, setAllowExternalAi] = useState(Boolean(user?.preferences?.allow_external_ai));
  const [retentionDays, setRetentionDays] = useState(user?.preferences?.retention_days || 30);
  const [saving, setSaving] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState("");
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (user) {
      setName(user.name);
      setTheme(user.preferences.theme);
      setLanguage(user.preferences.language);
      setSaveHistory(user.preferences.save_scan_history);
      setAllowExternalAi(user.preferences.allow_external_ai);
      setRetentionDays(user.preferences.retention_days);
    }
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const profileRes = await apiClient.patch<User>("/auth/me", { name });
      const prefRes = await apiClient.patch<UserPreferences>("/auth/preferences", {
        theme,
        language,
        save_scan_history: saveHistory,
        allow_external_ai: allowExternalAi,
        retention_days: retentionDays,
      });
      setUserState({ ...profileRes.data, preferences: prefRes.data });
      updatePreferencesState(prefRes.data);
      toast.success("Settings updated.");
    } catch (error) {
      toast.error(extractApiError(error, "Failed to update settings."));
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteAccount = async () => {
    if (deleteConfirm !== "DELETE") {
      toast.error("Type DELETE in uppercase to confirm account deletion.");
      return;
    }
    setDeleting(true);
    try {
      await apiClient.delete("/auth/account");
      setUserState(null);
      toast.success("Your account and associated scan history have been deleted.");
      navigate("/", { replace: true });
    } catch (error) {
      toast.error(extractApiError(error, "Failed to delete account."));
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Account & Privacy Settings</h1>
        <p className="text-sm text-text-muted">Manage your profile, interface theme, language, and data retention controls.</p>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Profile</CardTitle>
            <CardDescription>Basic account details.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="settings-name">Full Name</Label>
              <Input id="settings-name" value={name} onChange={(e) => setName(e.target.value)} minLength={2} maxLength={120} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="settings-email">Email</Label>
              <Input id="settings-email" value={user?.email || ""} disabled />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Preferences & Privacy</CardTitle>
            <CardDescription>Control appearance, AI consent, and scan history storage.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid sm:grid-cols-3 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="pref-theme">Theme</Label>
                <select
                  id="pref-theme"
                  value={theme}
                  onChange={(e) => setTheme(e.target.value as ThemeMode)}
                  className="h-10 w-full rounded-lg border border-border-subtle bg-bg-secondary/70 px-3 text-sm"
                >
                  <option value="dark">Dark (Cybersecurity)</option>
                  <option value="light">Light</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="pref-lang">Preferred Language</Label>
                <select
                  id="pref-lang"
                  value={language}
                  onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                  className="h-10 w-full rounded-lg border border-border-subtle bg-bg-secondary/70 px-3 text-sm"
                >
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                  <option value="hinglish">Hinglish</option>
                </select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="pref-retention">History Retention (Days)</Label>
                <Input
                  id="pref-retention"
                  type="number"
                  min={1}
                  max={365}
                  value={retentionDays}
                  onChange={(e) => setRetentionDays(Number(e.target.value) || 30)}
                />
              </div>
            </div>

            <div className="space-y-3 pt-2 text-sm">
              <label className="flex items-start gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={saveHistory}
                  onChange={(e) => setSaveHistory(e.target.checked)}
                  className="mt-1 accent-emerald-500"
                />
                <span>
                  <strong>Opt-in Scan History:</strong> Store sanitized scan summaries in PostgreSQL for your dashboard and PDF downloads.
                </span>
              </label>

              <label className="flex items-start gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={allowExternalAi}
                  onChange={(e) => setAllowExternalAi(e.target.checked)}
                  className="mt-1 accent-cyan-500"
                />
                <span>
                  <strong>External Intelligence Consent:</strong> Allow sending PII-redacted text to Gemini and public URLs to VirusTotal when API keys are configured.
                </span>
              </label>
            </div>

            <Button type="submit" disabled={saving}>
              {saving && <Loader2 className="h-4 w-4 animate-spin" />}
              Save Preferences
            </Button>
          </CardContent>
        </Card>
      </form>

      <Card className="border-red-500/35">
        <CardHeader>
          <CardTitle className="text-red-400">Danger Zone — Delete Account</CardTitle>
          <CardDescription>
            Permanently remove your profile, preferences, refresh sessions, feedback, and saved scan history.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="space-y-1.5">
            <Label htmlFor="delete-confirm">Type DELETE to confirm</Label>
            <Input
              id="delete-confirm"
              value={deleteConfirm}
              onChange={(e) => setDeleteConfirm(e.target.value)}
              placeholder="DELETE"
            />
          </div>
          <Button variant="destructive" onClick={handleDeleteAccount} disabled={deleting || deleteConfirm !== "DELETE"}>
            {deleting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
            Permanently Delete Account
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
