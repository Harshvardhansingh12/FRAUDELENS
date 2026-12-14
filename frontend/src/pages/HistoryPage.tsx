import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Search, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { apiClient, extractApiError } from "@/services/api";
import type { ScanListResponse } from "@/types/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

export function HistoryPage() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [riskLevel, setRiskLevel] = useState("");
  const [category, setCategory] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const historyQuery = useQuery({
    queryKey: ["scan-history", page, search, riskLevel, category, dateFrom, dateTo],
    queryFn: async () => {
      const params = new URLSearchParams({ page: String(page), page_size: "10" });
      if (search.trim()) params.set("search", search.trim());
      if (riskLevel) params.set("risk_level", riskLevel);
      if (category) params.set("category", category);
      if (dateFrom) params.set("date_from", new Date(dateFrom).toISOString());
      if (dateTo) params.set("date_to", new Date(`${dateTo}T23:59:59`).toISOString());
      return (await apiClient.get<ScanListResponse>(`/scans?${params.toString()}`)).data;
    },
  });

  const deleteOneMutation = useMutation({
    mutationFn: async (id: string) => apiClient.delete(`/scans/${id}`),
    onSuccess: () => {
      toast.success("Scan deleted.");
      queryClient.invalidateQueries({ queryKey: ["scan-history"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-stats"] });
    },
    onError: (err) => toast.error(extractApiError(err, "Failed to delete scan.")),
  });

  const clearAllMutation = useMutation({
    mutationFn: async () => apiClient.delete("/scans"),
    onSuccess: () => {
      toast.success("Scan history cleared.");
      queryClient.invalidateQueries({ queryKey: ["scan-history"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-stats"] });
    },
    onError: (err) => toast.error(extractApiError(err, "Failed to clear history.")),
  });

  const handleExport = async (format: "csv" | "json") => {
    try {
      const res = await apiClient.get(`/scans/export?format=${format}`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement("a");
      a.href = url;
      a.setAttribute("download", `fraudlens-scan-history.${format}`);
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(extractApiError(err, "Export failed."));
    }
  };

  const data = historyQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Scan History</h1>
          <p className="text-sm text-text-muted">Search, filter, export, or delete your saved scam analyses.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={() => handleExport("csv")}>
            <Download className="h-4 w-4" /> Export CSV
          </Button>
          <Button variant="outline" size="sm" onClick={() => handleExport("json")}>
            <Download className="h-4 w-4" /> Export JSON
          </Button>
          <Button
            variant="destructive"
            size="sm"
            disabled={!data?.total || clearAllMutation.isPending}
            onClick={() => {
              if (window.confirm("Permanently clear all saved scans?")) {
                clearAllMutation.mutate();
              }
            }}
          >
            <Trash2 className="h-4 w-4" /> Clear All
          </Button>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4 grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="relative lg:col-span-2">
            <Search className="h-4 w-4 text-text-muted absolute left-3 top-1/2 -translate-y-1/2" />
            <Input
              aria-label="Search scans"
              className="pl-9"
              placeholder="Search text or explanation..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>

          <select
            aria-label="Filter by risk level"
            value={riskLevel}
            onChange={(e) => {
              setRiskLevel(e.target.value);
              setPage(1);
            }}
            className="h-10 rounded-lg border border-border-subtle bg-bg-secondary/70 px-3 text-sm"
          >
            <option value="">All Risk Levels</option>
            <option value="high">High Risk</option>
            <option value="suspicious">Suspicious</option>
            <option value="low">Low Risk</option>
            <option value="insufficient_evidence">Insufficient Evidence</option>
          </select>

          <select
            aria-label="Filter by category"
            value={category}
            onChange={(e) => {
              setCategory(e.target.value);
              setPage(1);
            }}
            className="h-10 rounded-lg border border-border-subtle bg-bg-secondary/70 px-3 text-sm"
          >
            <option value="">All Categories</option>
            <option value="phishing">Phishing</option>
            <option value="fake_kyc">Fake KYC</option>
            <option value="job_scam">Job Scam</option>
            <option value="upi_scam">UPI Scam</option>
            <option value="otp_fraud">OTP Fraud</option>
            <option value="lottery_scam">Lottery Scam</option>
            <option value="investment_scam">Investment Scam</option>
            <option value="legitimate">Legitimate</option>
          </select>

          <div className="flex gap-2">
            <Input type="date" aria-label="From date" value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(1); }} />
            <Input type="date" aria-label="To date" value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(1); }} />
          </div>
        </CardContent>
      </Card>

      {/* Results */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Saved Scans ({data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {historyQuery.isLoading ? (
            <div className="space-y-3">
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-16 w-full" />
            </div>
          ) : !data?.items.length ? (
            <div className="py-12 text-center text-sm text-text-muted">
              No saved scans match your filters. Enable &quot;Save scan to my history&quot; in the{" "}
              <Link to="/scanner" className="text-emerald-400 underline">Scanner</Link> to build history.
            </div>
          ) : (
            <div className="divide-y divide-border-subtle">
              {data.items.map((item) => (
                <div key={item.id} className="py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <Link to={`/scans/${item.id}`} className="min-w-0 flex-1 group">
                    <p className="text-sm font-medium group-hover:text-emerald-400 transition-colors truncate">
                      {item.sanitized_input}
                    </p>
                    <p className="text-xs text-text-muted mt-0.5">
                      {item.scan_type.toUpperCase()} • {item.scam_category.replace(/_/g, " ")} •{" "}
                      {new Date(item.created_at).toLocaleString()}
                    </p>
                  </Link>
                  <div className="flex items-center gap-2 shrink-0">
                    <Badge
                      variant={
                        item.risk_level === "high"
                          ? "high"
                          : item.risk_level === "suspicious"
                            ? "suspicious"
                            : item.risk_level === "low"
                              ? "low"
                              : "neutral"
                      }
                    >
                      {item.risk_score}/100 ({item.risk_level})
                    </Badge>
                    <Button variant="outline" size="sm" asChild>
                      <Link to={`/scans/${item.id}`}>View</Link>
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Delete scan"
                      onClick={() => item.id && deleteOneMutation.mutate(item.id)}
                    >
                      <Trash2 className="h-4 w-4 text-red-400" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}

          {data && data.total_pages > 1 && (
            <div className="flex items-center justify-between pt-4 border-t border-border-subtle mt-4 text-xs text-text-muted">
              <span>
                Page {data.page} of {data.total_pages}
              </span>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                  Previous
                </Button>
                <Button variant="outline" size="sm" disabled={page >= data.total_pages} onClick={() => setPage((p) => p + 1)}>
                  Next
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
