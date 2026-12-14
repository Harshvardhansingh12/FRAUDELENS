import { useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  Info,
  Loader2,
  MessageSquarePlus,
  ShieldAlert,
} from "lucide-react";
import { toast } from "sonner";
import { apiClient, extractApiError } from "@/services/api";
import type { FeedbackCreatePayload, ScanResult } from "@/types/api";
import { RiskGauge } from "@/components/RiskGauge";
import { HighlightedText } from "@/components/HighlightedText";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";

export function AnalysisResultPage() {
  const { scanId } = useParams<{ scanId: string }>();
  const location = useLocation();
  const stateResult = (location.state as { result?: ScanResult } | null)?.result;

  const [feedbackLabel, setFeedbackLabel] = useState<FeedbackCreatePayload["reported_label"]>("confirmed_scam");
  const [feedbackComment, setFeedbackComment] = useState("");
  const [submittingFeedback, setSubmittingFeedback] = useState(false);
  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  const scanQuery = useQuery({
    queryKey: ["scan-detail", scanId],
    queryFn: async () => (await apiClient.get<ScanResult>(`/scans/${scanId}`)).data,
    enabled: Boolean(scanId) && !stateResult,
  });

  const result = stateResult || scanQuery.data;

  if (scanQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-56 w-full" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  if (!result) {
    return (
      <Card>
        <CardContent className="p-8 text-center space-y-3">
          <AlertCircle className="h-10 w-10 text-amber-400 mx-auto" />
          <h2 className="text-lg font-semibold">Analysis Result Not Found</h2>
          <p className="text-sm text-text-muted">Run a new scan or open a saved scan from your history.</p>
          <Button asChild>
            <Link to="/scanner">Go to Scam Scanner</Link>
          </Button>
        </CardContent>
      </Card>
    );
  }

  const handleDownloadPdf = async () => {
    if (!result.id) return;
    setDownloadingPdf(true);
    try {
      const response = await apiClient.get(`/scans/${result.id}/report`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([response.data], { type: "application/pdf" }));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `fraudlens-report-${result.id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success("PDF report downloaded.");
    } catch (error) {
      toast.error(extractApiError(error, "Failed to download PDF report."));
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!result.id) return;
    setSubmittingFeedback(true);
    try {
      await apiClient.post(`/scans/${result.id}/feedback`, {
        reported_label: feedbackLabel,
        comments: feedbackComment.trim() || undefined,
      });
      setFeedbackSubmitted(true);
      toast.success("Thank you! Feedback recorded for analyst review.");
    } catch (error) {
      toast.error(extractApiError(error, "Could not submit feedback."));
    } finally {
      setSubmittingFeedback(false);
    }
  };

  const comp = result.components;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Button variant="outline" size="sm" asChild>
            <Link to="/scanner">
              <ArrowLeft className="h-4 w-4" /> New Scan
            </Link>
          </Button>
          <div>
            <h1 className="text-xl font-bold tracking-tight">Analysis Report</h1>
            <p className="text-xs text-text-muted">
              {result.scan_type.toUpperCase()} • {new Date(result.created_at).toLocaleString()} • Model:{" "}
              <span className="font-mono">{result.model_version}</span>
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {result.id ? (
            <Button variant="cyan" size="sm" onClick={handleDownloadPdf} disabled={downloadingPdf}>
              {downloadingPdf ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
              Download PDF Report
            </Button>
          ) : (
            <Badge variant="neutral">Ephemeral scan (not saved to history)</Badge>
          )}
        </div>
      </div>

      {result.degraded_modes.length > 0 && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200 flex items-start gap-2.5">
          <Info className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold">Degraded Mode Notice:</span> Some external or optional components were unavailable (
            {result.degraded_modes.join(", ")}). Missing signals were excluded and never treated as proof of safety.
          </div>
        </div>
      )}

      {/* Top Summary */}
      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="flex flex-col items-center justify-center p-6">
          <RiskGauge score={result.risk_score} riskLevel={result.risk_level} />
          <div className="mt-4 flex flex-wrap justify-center gap-2">
            <Badge variant="cyan">Category: {result.scam_category.replace(/_/g, " ")}</Badge>
            <Badge variant="neutral">Coverage: {Math.round(comp.analysis_coverage * 100)}%</Badge>
          </div>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Contextual Explanation & Classification Rationale</CardTitle>
            <CardDescription>{comp.classification_reason}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm leading-relaxed text-text-primary">{result.explanation}</p>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
              {[
                { label: "ML Model", score: comp.ml_score, weight: comp.effective_weights.ml },
                { label: "Rule Engine", score: comp.rule_score, weight: comp.effective_weights.rule },
                { label: "Gemini AI", score: comp.ai_score, weight: comp.effective_weights.ai },
                { label: "URL Intel", score: comp.url_score, weight: comp.effective_weights.url },
              ].map((item) => (
                <div key={item.label} className="rounded-lg bg-bg-secondary/75 border border-border-subtle p-3">
                  <p className="text-[11px] text-text-muted">{item.label}</p>
                  <p className="text-lg font-bold mt-0.5">{item.score !== null ? `${Math.round(item.score)}` : "N/A"}</p>
                  <p className="text-[10px] text-text-muted">
                    {item.weight !== undefined ? `Weight: ${Math.round(item.weight * 100)}%` : "Excluded"}
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Inspected Content with Highlighted Phrases */}
      <Card>
        <CardHeader>
          <CardTitle>Sanitized Input & Highlighted Suspicious Phrases</CardTitle>
          <CardDescription>PII such as phone numbers, OTPs, and card patterns are redacted.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="rounded-lg bg-bg-main/80 border border-border-subtle p-4 text-sm font-mono leading-relaxed">
            <HighlightedText text={result.sanitized_input} phrases={result.highlighted_phrases} />
          </div>
        </CardContent>
      </Card>

      {/* Red Flags & Recommendations */}
      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-red-400" /> Detected Red Flags ({result.red_flags.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {result.red_flags.length === 0 ? (
              <p className="text-sm text-text-muted">No specific fraud indicators were triggered.</p>
            ) : (
              <div className="space-y-3">
                {result.red_flags.map((flag, i) => (
                  <div key={`${flag.type}-${i}`} className="rounded-lg border border-border-subtle bg-bg-secondary/60 p-3 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold uppercase tracking-wide">{flag.type.replace(/_/g, " ")}</span>
                      <Badge
                        variant={
                          flag.severity === "critical" || flag.severity === "high"
                            ? "high"
                            : flag.severity === "medium"
                              ? "suspicious"
                              : "neutral"
                        }
                      >
                        {flag.severity}
                      </Badge>
                    </div>
                    <p className="text-xs text-text-muted">{flag.description}</p>
                    <p className="text-xs font-mono text-amber-300">Evidence: {flag.evidence}</p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Recommended Safety Actions
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {result.recommended_actions.map((rec, i) => (
              <div key={i} className="flex items-start gap-2.5 rounded-lg bg-bg-secondary/60 border border-border-subtle p-3 text-sm">
                <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                <span>{rec}</span>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* URL / OCR / QR Evidence */}
      {(result.url_reputation || result.ocr_metadata || result.qr_payload) && (
        <div className="grid md:grid-cols-2 gap-6">
          {result.url_reputation && (
            <Card>
              <CardHeader>
                <CardTitle>URL Lexical & Reputation Details</CardTitle>
              </CardHeader>
              <CardContent className="text-xs font-mono space-y-2">
                <pre className="overflow-x-auto rounded-lg bg-bg-main p-3 border border-border-subtle">
                  {JSON.stringify(result.url_reputation, null, 2)}
                </pre>
              </CardContent>
            </Card>
          )}
          {(result.ocr_metadata || result.qr_payload) && (
            <Card>
              <CardHeader>
                <CardTitle>{result.ocr_metadata ? "OCR Extraction Metadata" : "Decoded QR Payload"}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs font-mono">
                <pre className="overflow-x-auto rounded-lg bg-bg-main p-3 border border-border-subtle">
                  {JSON.stringify(result.ocr_metadata || result.qr_payload, null, 2)}
                </pre>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* Evidence & Limitations */}
      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Available Evidence</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-xs text-text-muted">
            {result.available_evidence.length === 0 ? (
              <p>No additional component evidence logged.</p>
            ) : (
              result.available_evidence.map((ev, idx) => (
                <p key={idx} className="flex items-start gap-2">
                  <Info className="h-3.5 w-3.5 text-cyan-400 shrink-0 mt-0.5" />
                  <span>{ev}</span>
                </p>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-400" /> Analysis Limitations
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-xs text-text-muted">
            {result.limitations.map((lim, idx) => (
              <p key={idx} className="flex items-start gap-2">
                <AlertTriangle className="h-3.5 w-3.5 text-amber-400 shrink-0 mt-0.5" />
                <span>{lim}</span>
              </p>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* Feedback */}
      {result.id && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MessageSquarePlus className="h-4 w-4 text-emerald-400" /> Analyst Feedback
            </CardTitle>
            <CardDescription>
              Help log classification accuracy (feedback is stored for review and never automatically retrains production models).
            </CardDescription>
          </CardHeader>
          <CardContent>
            {feedbackSubmitted ? (
              <p className="text-sm text-emerald-400">Feedback recorded for this scan. Thank you!</p>
            ) : (
              <form onSubmit={handleFeedbackSubmit} className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  {(
                    [
                      ["confirmed_scam", "Confirmed Scam"],
                      ["false_positive", "False Positive (Safe)"],
                      ["false_negative", "Missed Scam"],
                      ["uncertain", "Uncertain"],
                    ] as const
                  ).map(([val, lbl]) => (
                    <button
                      key={val}
                      type="button"
                      onClick={() => setFeedbackLabel(val)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-medium border ${
                        feedbackLabel === val
                          ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
                          : "bg-bg-secondary text-text-muted border-border-subtle"
                      }`}
                    >
                      {lbl}
                    </button>
                  ))}
                </div>
                <Textarea
                  value={feedbackComment}
                  onChange={(e) => setFeedbackComment(e.target.value)}
                  placeholder="Optional notes on why this result looked accurate or inaccurate..."
                  className="min-h-[75px]"
                />
                <Button type="submit" size="sm" disabled={submittingFeedback}>
                  {submittingFeedback && <Loader2 className="h-4 w-4 animate-spin" />}
                  Submit Feedback
                </Button>
              </form>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
