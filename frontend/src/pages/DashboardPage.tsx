import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Info,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "@/services/api";
import type { CategoryPoint, DashboardStats, TrendPoint } from "@/types/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

const TIPS = [
  "You never need to enter a UPI PIN or approve a collect request to receive money.",
  "Banks and government portals never threaten immediate account closure via random links.",
  "Legitimate employers never ask for registration fees, laptop deposits, or training charges.",
  "Always inspect decoded QR destinations before scanning with a banking or payment app.",
];

export function DashboardPage() {
  const statsQuery = useQuery({
    queryKey: ["dashboard-stats"],
    queryFn: async () => (await apiClient.get<DashboardStats>("/dashboard/stats")).data,
  });

  const trendsQuery = useQuery({
    queryKey: ["dashboard-trends"],
    queryFn: async () => (await apiClient.get<{ trends: TrendPoint[] }>("/dashboard/trends?days=14")).data.trends,
  });

  const categoriesQuery = useQuery({
    queryKey: ["dashboard-categories"],
    queryFn: async () => (await apiClient.get<{ categories: CategoryPoint[] }>("/dashboard/categories")).data.categories,
  });

  const stats = statsQuery.data;
  const trends = trendsQuery.data || [];
  const categories = categoriesQuery.data || [];

  const statCards = [
    {
      label: "Total Saved Scans",
      value: stats?.total_scans ?? 0,
      icon: Activity,
      accent: "text-cyan-400",
    },
    {
      label: "High-Risk Findings",
      value: stats?.high_risk_scans ?? 0,
      icon: ShieldAlert,
      accent: "text-red-400",
    },
    {
      label: "Suspicious Findings",
      value: stats?.suspicious_scans ?? 0,
      icon: AlertTriangle,
      accent: "text-amber-400",
    },
    {
      label: "Low-Risk Findings",
      value: stats?.low_risk_scans ?? 0,
      icon: CheckCircle2,
      accent: "text-emerald-400",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Security Overview</h1>
          <p className="text-sm text-text-muted">Live statistics computed strictly from your saved scans.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" asChild>
            <Link to="/scanner?tab=url">Check URL</Link>
          </Button>
          <Button asChild>
            <Link to="/scanner">
              <ScanSearch className="h-4 w-4" /> Open Universal Scanner
            </Link>
          </Button>
        </div>
      </div>

      {stats && !stats.save_scan_history_enabled && (
        <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-sm">
          <div className="flex items-start gap-2.5">
            <Info className="h-4 w-4 text-cyan-400 shrink-0 mt-0.5" />
            <p className="text-text-primary">
              <span className="font-semibold">Privacy Mode Active:</span> Scan history saving is off by default. Enable it in{" "}
              <Link to="/settings" className="text-cyan-400 underline">Settings</Link> or per scan to populate analytics.
            </p>
          </div>
          <Button size="sm" variant="outline" asChild>
            <Link to="/settings">Manage Privacy</Link>
          </Button>
        </div>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <Card key={card.label}>
              <CardContent className="p-5 flex items-center justify-between">
                <div>
                  <p className="text-xs font-medium text-text-muted">{card.label}</p>
                  {statsQuery.isLoading ? (
                    <Skeleton className="h-8 w-16 mt-2" />
                  ) : (
                    <p className="text-2xl font-bold mt-1">{card.value}</p>
                  )}
                </div>
                <div className="h-10 w-10 rounded-lg bg-bg-secondary border border-border-subtle flex items-center justify-center">
                  <Icon className={`h-5 w-5 ${card.accent}`} />
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Charts */}
      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Scan Activity (Last 14 Days)</CardTitle>
            <CardDescription>Daily volume of saved scans and high-risk alerts.</CardDescription>
          </CardHeader>
          <CardContent className="h-64">
            {trendsQuery.isLoading ? (
              <Skeleton className="h-full w-full" />
            ) : trends.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center text-sm text-text-muted">
                <Activity className="h-8 w-8 mb-2 opacity-50" />
                No saved scan trends yet. Run a scan with history saving enabled.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="date" stroke="#94A3B8" fontSize={11} />
                  <YAxis allowDecimals={false} stroke="#94A3B8" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#111827",
                      border: "1px solid rgba(148,163,184,0.2)",
                      borderRadius: "8px",
                    }}
                  />
                  <Area type="monotone" dataKey="total" name="Total Scans" stroke="#06B6D4" fill="rgba(6,182,212,0.2)" />
                  <Area type="monotone" dataKey="high_risk" name="High Risk" stroke="#EF4444" fill="rgba(239,68,68,0.2)" />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Scam Category Distribution</CardTitle>
            <CardDescription>Breakdown of detected classifications across your saved scans.</CardDescription>
          </CardHeader>
          <CardContent className="h-64">
            {categoriesQuery.isLoading ? (
              <Skeleton className="h-full w-full" />
            ) : categories.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center text-sm text-text-muted">
                <ShieldCheck className="h-8 w-8 mb-2 opacity-50" />
                No categorized scans recorded yet.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categories}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="category" stroke="#94A3B8" fontSize={11} />
                  <YAxis allowDecimals={false} stroke="#94A3B8" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#111827",
                      border: "1px solid rgba(148,163,184,0.2)",
                      borderRadius: "8px",
                    }}
                  />
                  <Bar dataKey="count" name="Scans" fill="#10B981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recent Scans & Tips */}
      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Recent Scan History</CardTitle>
              <CardDescription>Your latest 5 saved analyses.</CardDescription>
            </div>
            <Button variant="ghost" size="sm" asChild>
              <Link to="/history">
                View all <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </CardHeader>
          <CardContent>
            {statsQuery.isLoading ? (
              <div className="space-y-2">
                <Skeleton className="h-14 w-full" />
                <Skeleton className="h-14 w-full" />
              </div>
            ) : !stats?.recent_scans.length ? (
              <div className="py-8 text-center text-sm text-text-muted">
                No saved scans yet. Start a check in the{" "}
                <Link to="/scanner" className="text-emerald-400 underline">Scam Scanner</Link>.
              </div>
            ) : (
              <div className="divide-y divide-border-subtle">
                {stats.recent_scans.map((scan) => (
                  <Link
                    key={scan.id}
                    to={`/scans/${scan.id}`}
                    className="py-3 flex items-center justify-between gap-4 hover:bg-bg-secondary/50 px-2 rounded-lg transition-colors"
                  >
                    <div className="min-w-0">
                      <p className="text-sm font-medium truncate">{scan.sanitized_input}</p>
                      <p className="text-xs text-text-muted">
                        {scan.scan_type.toUpperCase()} • {scan.scam_category.replace("_", " ")} •{" "}
                        {new Date(scan.created_at).toLocaleString()}
                      </p>
                    </div>
                    <Badge
                      variant={
                        scan.risk_level === "high"
                          ? "high"
                          : scan.risk_level === "suspicious"
                            ? "suspicious"
                            : scan.risk_level === "low"
                              ? "low"
                              : "neutral"
                      }
                    >
                      {scan.risk_score}/100
                    </Badge>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Safety Reminders</CardTitle>
            <CardDescription>Essential habits to stay protected.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {TIPS.map((tip) => (
              <div key={tip} className="rounded-lg bg-bg-secondary/70 border border-border-subtle p-3 text-xs text-text-muted leading-relaxed">
                {tip}
              </div>
            ))}
            <Button variant="outline" size="sm" className="w-full" asChild>
              <Link to="/awareness">Explore Awareness Center</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
