import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  Briefcase,
  CreditCard,
  Eraser,
  FileSearch,
  Globe,
  Loader2,
  Mail,
  MessageSquareWarning,
  QrCode,
  ScanSearch,
  Sparkles,
  Upload,
} from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { apiClient, extractApiError } from "@/services/api";
import type { LanguageCode, ScanResult, ScanType } from "@/types/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/utils/cn";

const TABS: { id: ScanType; label: string; icon: typeof MessageSquareWarning }[] = [
  { id: "text", label: "Text & SMS", icon: MessageSquareWarning },
  { id: "email", label: "Email", icon: Mail },
  { id: "url", label: "Website URL", icon: Globe },
  { id: "job", label: "Job Offer", icon: Briefcase },
  { id: "screenshot", label: "Screenshot", icon: FileSearch },
  { id: "payment", label: "UPI & Payment", icon: CreditCard },
  { id: "qr", label: "QR Code", icon: QrCode },
];

const MAX_FILE_BYTES = 5 * 1024 * 1024;
const ALLOWED_MIME = new Set(["image/png", "image/jpeg", "image/webp"]);

export function ScannerPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = (searchParams.get("tab") as ScanType) || "text";
  const [activeTab, setActiveTab] = useState<ScanType>(
    TABS.some((t) => t.id === initialTab) ? initialTab : "text"
  );

  const [saveHistory, setSaveHistory] = useState<boolean>(Boolean(user?.preferences?.save_scan_history));
  const [useExternalAi, setUseExternalAi] = useState<boolean>(Boolean(user?.preferences?.allow_external_ai));
  const [language, setLanguage] = useState<LanguageCode>(user?.preferences?.language || "en");
  const [isScanning, setIsScanning] = useState(false);

  // Text
  const [textInput, setTextInput] = useState("");
  // Email
  const [emailSubject, setEmailSubject] = useState("");
  const [emailSender, setEmailSender] = useState("");
  const [emailReplyTo, setEmailReplyTo] = useState("");
  const [emailBody, setEmailBody] = useState("");
  const [emailHeaders, setEmailHeaders] = useState("");
  // URL
  const [urlInput, setUrlInput] = useState("");
  // Job
  const [jobTitle, setJobTitle] = useState("");
  const [jobCompany, setJobCompany] = useState("");
  const [jobSalary, setJobSalary] = useState("");
  const [jobContact, setJobContact] = useState("");
  const [jobDesc, setJobDesc] = useState("");
  // Payment
  const [payMessage, setPayMessage] = useState("");
  const [payUpiId, setPayUpiId] = useState("");
  const [payAmount, setPayAmount] = useState("");
  const [payType, setPayType] = useState<"collect_request" | "refund" | "cashback" | "support" | "qr_pay" | "other">("other");
  // Screenshot & QR
  const [screenshotFile, setScreenshotFile] = useState<File | null>(null);
  const [ocrEditedText, setOcrEditedText] = useState("");
  const [ocrPreviewResult, setOcrPreviewResult] = useState<ScanResult | null>(null);
  const [qrFile, setQrFile] = useState<File | null>(null);

  useEffect(() => {
    if (user?.preferences) {
      setSaveHistory(user.preferences.save_scan_history);
      setUseExternalAi(user.preferences.allow_external_ai);
      setLanguage(user.preferences.language);
    }
  }, [user]);

  const handleTabChange = (tab: ScanType) => {
    setActiveTab(tab);
    setSearchParams({ tab });
  };

  const resetCurrentTab = () => {
    setTextInput("");
    setEmailSubject("");
    setEmailSender("");
    setEmailReplyTo("");
    setEmailBody("");
    setEmailHeaders("");
    setUrlInput("");
    setJobTitle("");
    setJobCompany("");
    setJobSalary("");
    setJobContact("");
    setJobDesc("");
    setPayMessage("");
    setPayUpiId("");
    setPayAmount("");
    setPayType("other");
    setScreenshotFile(null);
    setOcrEditedText("");
    setOcrPreviewResult(null);
    setQrFile(null);
  };

  const loadSample = (kind: "scam" | "safe") => {
    if (activeTab === "text") {
      setTextInput(
        kind === "scam"
          ? "URGENT: Your SBI YONO account will be suspended within 2 hours due to incomplete KYC. Update PAN & OTP immediately at http://sbi-kyc-verify.top/login"
          : "Your order #408-9214451 is out for delivery today. Track via the official app."
      );
    } else if (activeTab === "email") {
      if (kind === "scam") {
        setEmailSubject("URGENT: Account Suspended - Verify KYC Immediately");
        setEmailSender("HDFC Security Desk <alert-verify88@gmail.com>");
        setEmailReplyTo("collect@verify-portal.xyz");
        setEmailBody("Dear customer, your netbanking account will be blocked in 2 hours. Submit your password and OTP at http://hdfc-verify-now.top/login");
      } else {
        setEmailSubject("Q4 Architecture Review Meeting Notes");
        setEmailSender("engineering@acmetech.com");
        setEmailReplyTo("engineering@acmetech.com");
        setEmailBody("Hi team, attached are the sprint notes from today's review. Let us sync tomorrow at 11 AM.");
      }
    } else if (activeTab === "url") {
      setUrlInput(
        kind === "scam"
          ? "http://sbi-kyc-login.verify-help.top/auth?redirect=http://192.168.1.10/collect"
          : "https://www.python.org/downloads/"
      );
    } else if (activeTab === "job") {
      if (kind === "scam") {
        setJobTitle("Work From Home Data Entry Operator");
        setJobCompany("Global Remote Solutions");
        setJobSalary("Rs 45,000/month");
        setJobContact("WhatsApp +91 9876543210");
        setJobDesc("Guaranteed job without interview! Zero skills needed. Pay refundable Rs 1,999 registration fee and laptop security deposit today to receive offer letter.");
      } else {
        setJobTitle("Backend Software Engineer");
        setJobCompany("Acme Cloud Systems");
        setJobSalary("Competitive");
        setJobContact("careers@acmecloud.example");
        setJobDesc("Apply via our official careers portal. Interviews consist of two technical rounds. No fees or deposits are ever charged to candidates.");
      }
    } else if (activeTab === "payment") {
      if (kind === "scam") {
        setPayType("collect_request");
        setPayUpiId("cashback-desk@okaxis");
        setPayAmount("2499");
        setPayMessage("Congratulations! Your Rs 2,499 refund is approved. Accept the PhonePe collect request and enter your UPI PIN to receive money.");
      } else {
        setPayType("other");
        setPayUpiId("bookshop@okicici");
        setPayAmount("350");
        setPayMessage("Payment of Rs 350 for order receipt #8821 at City Bookstore.");
      }
    }
  };

  const validateImageFile = (file: File | null): file is File => {
    if (!file) {
      toast.error("Please choose a PNG, JPEG, or WEBP image file.");
      return false;
    }
    if (!ALLOWED_MIME.has(file.type)) {
      toast.error("Unsupported file format. Only PNG, JPEG, and WEBP images are allowed.");
      return false;
    }
    if (file.size > MAX_FILE_BYTES) {
      toast.error("File exceeds the maximum 5 MB upload limit.");
      return false;
    }
    return true;
  };

  const navigateWithResult = (result: ScanResult) => {
    if (result.id) {
      navigate(`/scans/${result.id}`, { state: { result } });
    } else {
      navigate("/results", { state: { result } });
    }
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsScanning(true);
    const common = {
      save_history: saveHistory,
      use_external_ai: useExternalAi,
      language,
    };

    try {
      let result: ScanResult;
      if (activeTab === "text") {
        if (textInput.trim().length < 5) {
          toast.error("Enter at least 5 characters of text to analyze.");
          return;
        }
        result = (await apiClient.post<ScanResult>("/scan/text", { text: textInput, ...common })).data;
      } else if (activeTab === "email") {
        if (!emailSubject.trim() || !emailSender.trim() || emailBody.trim().length < 5) {
          toast.error("Provide email subject, sender address, and body.");
          return;
        }
        result = (
          await apiClient.post<ScanResult>("/scan/email", {
            subject: emailSubject,
            sender: emailSender,
            reply_to: emailReplyTo || undefined,
            body: emailBody,
            headers: emailHeaders || undefined,
            ...common,
          })
        ).data;
      } else if (activeTab === "url") {
        if (urlInput.trim().length < 4) {
          toast.error("Enter a valid URL to inspect.");
          return;
        }
        result = (await apiClient.post<ScanResult>("/scan/url", { url: urlInput, ...common })).data;
      } else if (activeTab === "job") {
        if (jobDesc.trim().length < 10) {
          toast.error("Provide at least 10 characters of job offer details.");
          return;
        }
        result = (
          await apiClient.post<ScanResult>("/scan/job", {
            title: jobTitle || undefined,
            company: jobCompany || undefined,
            salary_offered: jobSalary || undefined,
            contact_channel: jobContact || undefined,
            description: jobDesc,
            ...common,
          })
        ).data;
      } else if (activeTab === "payment") {
        if (payMessage.trim().length < 5) {
          toast.error("Provide the payment request message.");
          return;
        }
        result = (
          await apiClient.post<ScanResult>("/scan/payment", {
            message: payMessage,
            upi_id: payUpiId || undefined,
            amount: payAmount || undefined,
            request_type: payType,
            ...common,
          })
        ).data;
      } else if (activeTab === "screenshot") {
        const formData = new FormData();
        if (ocrEditedText.trim()) {
          formData.append("edited_text", ocrEditedText.trim());
        } else {
          if (!validateImageFile(screenshotFile)) return;
          formData.append("file", screenshotFile);
        }
        formData.append("save_history", String(saveHistory));
        formData.append("use_external_ai", String(useExternalAi));
        formData.append("language", language);

        result = (await apiClient.post<ScanResult>("/scan/screenshot", formData)).data;
      } else {
        if (!validateImageFile(qrFile)) return;
        const formData = new FormData();
        formData.append("file", qrFile);
        formData.append("save_history", String(saveHistory));
        formData.append("use_external_ai", String(useExternalAi));
        formData.append("language", language);
        result = (await apiClient.post<ScanResult>("/scan/qr", formData)).data;
      }

      navigateWithResult(result);
    } catch (error) {
      toast.error(extractApiError(error, "Analysis failed. Please verify inputs and try again."));
    } finally {
      setIsScanning(false);
    }
  };

  const handleExtractOcrPreview = async () => {
    if (!validateImageFile(screenshotFile)) return;
    setIsScanning(true);
    try {
      const formData = new FormData();
      formData.append("file", screenshotFile);
      formData.append("save_history", "false");
      formData.append("use_external_ai", "false");
      formData.append("language", language);
      const res = await apiClient.post<ScanResult>("/scan/screenshot", formData);
      setOcrPreviewResult(res.data);
      const extracted = (res.data.ocr_metadata?.extracted_text as string) || "";
      setOcrEditedText(extracted);
      toast.success("Text extracted! Review/edit below and click Analyze.");
    } catch (error) {
      toast.error(extractApiError(error, "OCR extraction failed."));
    } finally {
      setIsScanning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Universal Scam Scanner</h1>
          <p className="text-sm text-text-muted">Inspect suspicious messages, emails, links, jobs, screenshots, UPI requests, and QR codes.</p>
        </div>
        <div className="flex items-center gap-2">
          {activeTab !== "screenshot" && activeTab !== "qr" && (
            <>
              <Button type="button" variant="outline" size="sm" onClick={() => loadSample("scam")}>
                Sample Scam
              </Button>
              <Button type="button" variant="outline" size="sm" onClick={() => loadSample("safe")}>
                Sample Safe
              </Button>
            </>
          )}
          <Button type="button" variant="ghost" size="sm" onClick={resetCurrentTab}>
            <Eraser className="h-4 w-4" /> Clear
          </Button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Scanner modules">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => handleTabChange(tab.id)}
              className={cn(
                "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs sm:text-sm font-medium border transition-colors",
                active
                  ? "bg-emerald-500/15 text-emerald-400 border-emerald-500/40"
                  : "bg-bg-secondary/70 text-text-muted border-border-subtle hover:text-text-primary"
              )}
            >
              <Icon className="h-4 w-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{TABS.find((t) => t.id === activeTab)?.label} Analysis</CardTitle>
          <CardDescription>
            Submitted content is processed safely. Sensitive numbers and tokens are redacted prior to storage or external AI requests.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleAnalyze} className="space-y-5">
            {activeTab === "text" && (
              <div className="space-y-1.5">
                <div className="flex justify-between">
                  <Label htmlFor="text-input">SMS / Chat / Message Text</Label>
                  <span className="text-xs text-text-muted">{textInput.length} / 10000</span>
                </div>
                <Textarea
                  id="text-input"
                  maxLength={10000}
                  value={textInput}
                  onChange={(e) => setTextInput(e.target.value)}
                  placeholder="Paste the suspicious SMS, WhatsApp, or Telegram message here..."
                />
              </div>
            )}

            {activeTab === "email" && (
              <div className="space-y-4">
                <div className="grid sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="email-subject">Subject</Label>
                    <Input id="email-subject" maxLength={300} value={emailSubject} onChange={(e) => setEmailSubject(e.target.value)} placeholder="Urgent: Account verification" />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="email-sender">From (Sender Address)</Label>
                    <Input id="email-sender" maxLength={320} value={emailSender} onChange={(e) => setEmailSender(e.target.value)} placeholder="Support <alert@example.com>" />
                  </div>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="email-reply-to">Reply-To (Optional)</Label>
                  <Input id="email-reply-to" maxLength={320} value={emailReplyTo} onChange={(e) => setEmailReplyTo(e.target.value)} placeholder="reply@other-domain.com" />
                </div>
                <div className="space-y-1.5">
                  <div className="flex justify-between">
                    <Label htmlFor="email-body">Email Body</Label>
                    <span className="text-xs text-text-muted">{emailBody.length} / 15000</span>
                  </div>
                  <Textarea id="email-body" maxLength={15000} value={emailBody} onChange={(e) => setEmailBody(e.target.value)} placeholder="Paste the email content..." />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="email-headers">Email Headers (Optional — needed if checking Authentication-Results)</Label>
                  <Textarea id="email-headers" maxLength={5000} className="min-h-[75px] font-mono text-xs" value={emailHeaders} onChange={(e) => setEmailHeaders(e.target.value)} placeholder="Authentication-Results: spf=fail ..." />
                </div>
              </div>
            )}

            {activeTab === "url" && (
              <div className="space-y-2">
                <Label htmlFor="url-input">Website URL</Label>
                <Input
                  id="url-input"
                  maxLength={2048}
                  value={urlInput}
                  onChange={(e) => setUrlInput(e.target.value)}
                  placeholder="https://example-login-verify.top/..."
                />
                <p className="text-xs text-text-muted">
                  FraudLens AI inspects URL structure lexically and never opens or visits suspicious links. HTTPS alone does not prove legitimacy.
                </p>
              </div>
            )}

            {activeTab === "job" && (
              <div className="space-y-4">
                <div className="grid sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="job-title">Job Title (Optional)</Label>
                    <Input id="job-title" maxLength={200} value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} placeholder="Data Entry / Remote Associate" />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="job-company">Company Name (Optional)</Label>
                    <Input id="job-company" maxLength={200} value={jobCompany} onChange={(e) => setJobCompany(e.target.value)} placeholder="Company name" />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="job-salary">Salary Offered (Optional)</Label>
                    <Input id="job-salary" maxLength={150} value={jobSalary} onChange={(e) => setJobSalary(e.target.value)} placeholder="Rs 45,000/month" />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="job-contact">Contact Channel (Optional)</Label>
                    <Input id="job-contact" maxLength={200} value={jobContact} onChange={(e) => setJobContact(e.target.value)} placeholder="WhatsApp / Telegram / Email" />
                  </div>
                </div>
                <div className="space-y-1.5">
                  <div className="flex justify-between">
                    <Label htmlFor="job-desc">Offer Message / Job Description</Label>
                    <span className="text-xs text-text-muted">{jobDesc.length} / 15000</span>
                  </div>
                  <Textarea id="job-desc" maxLength={15000} value={jobDesc} onChange={(e) => setJobDesc(e.target.value)} placeholder="Paste the job offer, fee details, or onboarding instructions..." />
                </div>
              </div>
            )}

            {activeTab === "payment" && (
              <div className="space-y-4">
                <div className="grid sm:grid-cols-3 gap-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="pay-type">Request Type</Label>
                    <select
                      id="pay-type"
                      value={payType}
                      onChange={(e) => setPayType(e.target.value as typeof payType)}
                      className="h-10 w-full rounded-lg border border-border-subtle bg-bg-secondary/70 px-3 text-sm"
                    >
                      <option value="collect_request">Collect Request</option>
                      <option value="refund">Refund Offer</option>
                      <option value="cashback">Cashback / Reward</option>
                      <option value="support">Fake Customer Support</option>
                      <option value="qr_pay">QR Payment</option>
                      <option value="other">Other</option>
                    </select>
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="pay-upi">UPI ID / VPA (Optional)</Label>
                    <Input id="pay-upi" maxLength={150} value={payUpiId} onChange={(e) => setPayUpiId(e.target.value)} placeholder="example@okaxis" />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="pay-amount">Amount (Optional)</Label>
                    <Input id="pay-amount" maxLength={60} value={payAmount} onChange={(e) => setPayAmount(e.target.value)} placeholder="Rs 2,499" />
                  </div>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="pay-msg">Payment Message / Instructions</Label>
                  <Textarea id="pay-msg" maxLength={10000} value={payMessage} onChange={(e) => setPayMessage(e.target.value)} placeholder="Paste the payment request or cashback message..." />
                </div>
                <p className="text-xs text-amber-300">
                  Safety rule: Never enter your real UPI PIN, OTP, or banking password here or on any external site to receive money.
                </p>
              </div>
            )}

            {activeTab === "screenshot" && (
              <div className="space-y-4">
                <div className="rounded-xl border border-dashed border-border-subtle p-6 text-center space-y-3 bg-bg-secondary/40">
                  <Upload className="h-8 w-8 text-emerald-400 mx-auto" />
                  <div>
                    <Label htmlFor="screenshot-file" className="cursor-pointer text-emerald-400 hover:underline">
                      Choose Screenshot (PNG, JPEG, WEBP — max 5 MB)
                    </Label>
                    <Input
                      id="screenshot-file"
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      className="mt-2"
                      onChange={(e) => {
                        setScreenshotFile(e.target.files?.[0] || null);
                        setOcrEditedText("");
                        setOcrPreviewResult(null);
                      }}
                    />
                  </div>
                  {screenshotFile && (
                    <div className="flex items-center justify-center gap-3">
                      <span className="text-xs text-text-muted">{screenshotFile.name} ({Math.round(screenshotFile.size / 1024)} KB)</span>
                      <Button type="button" size="sm" variant="secondary" onClick={handleExtractOcrPreview} disabled={isScanning}>
                        Preview & Edit OCR Text
                      </Button>
                    </div>
                  )}
                </div>

                {(ocrEditedText || ocrPreviewResult) && (
                  <div className="space-y-2">
                    <Label htmlFor="ocr-edited">Extracted OCR Text (Editable before final analysis)</Label>
                    <Textarea
                      id="ocr-edited"
                      value={ocrEditedText}
                      onChange={(e) => setOcrEditedText(e.target.value)}
                      placeholder="Review or correct extracted screenshot text..."
                    />
                  </div>
                )}
              </div>
            )}

            {activeTab === "qr" && (
              <div className="rounded-xl border border-dashed border-border-subtle p-6 text-center space-y-3 bg-bg-secondary/40">
                <QrCode className="h-8 w-8 text-cyan-400 mx-auto" />
                <div>
                  <Label htmlFor="qr-file" className="cursor-pointer text-cyan-400 hover:underline">
                    Upload QR Code Image (PNG, JPEG, WEBP — max 5 MB)
                  </Label>
                  <Input
                    id="qr-file"
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    className="mt-2"
                    onChange={(e) => setQrFile(e.target.files?.[0] || null)}
                  />
                </div>
                {qrFile && (
                  <p className="text-xs text-text-muted">
                    Selected: {qrFile.name} ({Math.round(qrFile.size / 1024)} KB)
                  </p>
                )}
                <p className="text-xs text-text-muted">
                  Decoded QR URLs and UPI payment URIs are inspected passively and never auto-opened.
                </p>
              </div>
            )}

            {/* Consent & Privacy Controls */}
            <div className="rounded-xl bg-bg-secondary/70 border border-border-subtle p-4 grid sm:grid-cols-3 gap-4 items-center text-xs">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={saveHistory}
                  onChange={(e) => setSaveHistory(e.target.checked)}
                  className="rounded border-border-subtle accent-emerald-500"
                />
                <span>Save scan to my history</span>
              </label>

              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={useExternalAi}
                  onChange={(e) => setUseExternalAi(e.target.checked)}
                  className="rounded border-border-subtle accent-cyan-500"
                />
                <span className="inline-flex items-center gap-1">
                  <Sparkles className="h-3.5 w-3.5 text-cyan-400" /> Allow Gemini AI & VirusTotal
                </span>
              </label>

              <div className="flex items-center gap-2">
                <Label htmlFor="scan-lang" className="text-xs text-text-muted">Language:</Label>
                <select
                  id="scan-lang"
                  value={language}
                  onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                  className="h-8 rounded-md border border-border-subtle bg-bg-main px-2 text-xs"
                >
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                  <option value="hinglish">Hinglish</option>
                </select>
              </div>
            </div>

            <div className="flex justify-end">
              <Button type="submit" size="lg" disabled={isScanning}>
                {isScanning ? <Loader2 className="h-4 w-4 animate-spin" /> : <ScanSearch className="h-4 w-4" />}
                {isScanning ? "Analyzing..." : "Run FraudLens Analysis"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
