import { AlertTriangle, ExternalLink, PhoneCall, ShieldAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const TOPICS = [
  {
    title: "Phishing",
    tag: "Credential Theft",
    summary: "Attackers mimic banks, courier services, or cloud providers via lookalike domains and urgent links to steal passwords or card details.",
    tip: "Check the full domain name after '@' or before the first '/'; never rely on display names or HTTPS padlocks alone.",
  },
  {
    title: "Fake Job Offers",
    tag: "Advance-Fee Fraud",
    summary: "Scammers promise high-paying remote or data-entry roles without interviews and demand registration, training, or laptop security deposits.",
    tip: "Real employers never charge candidates fees to join. Verify openings on the company's official website.",
  },
  {
    title: "UPI Scams",
    tag: "Payment Trap",
    summary: "Fraudsters pose as buyers or support agents and send UPI 'Collect Requests' or claim you must enter your UPI PIN to receive cashback or refunds.",
    tip: "You NEVER need to enter a UPI PIN or approve a collect request to receive money—doing so debits your account.",
  },
  {
    title: "Fake KYC Messages",
    tag: "Urgency Lure",
    summary: "SMS or WhatsApp alerts threaten immediate bank account, SIM card, or wallet suspension unless you click a link to update PAN/Aadhaar KYC.",
    tip: "Update KYC only inside your bank's official app or branch—never via third-party shortened links.",
  },
  {
    title: "OTP Fraud",
    tag: "Account Takeover",
    summary: "Callers impersonate bank fraud teams or delivery agents and ask for a 6-digit OTP to 'cancel' a transaction or 'complete' verification.",
    tip: "Never read an OTP aloud or forward it—anyone asking for it is authorizing a transaction on your behalf.",
  },
  {
    title: "Investment Scams",
    tag: "Ponzi / Crypto",
    summary: "Telegram/WhatsApp groups advertise 'guaranteed 300% returns' or insider stock/crypto tips after initial small payouts to build false trust.",
    tip: "Any promise of guaranteed risk-free high returns is a red flag; verify advisors on SEBI's official registry.",
  },
  {
    title: "QR Code Scams",
    tag: "Malicious URI",
    summary: "Scammers send QR codes claiming you will receive money upon scanning, when in fact the QR embeds a debit/payment request or phishing URL.",
    tip: "Use FraudLens QR Inspector first, and never scan a QR with a payment app to receive funds.",
  },
  {
    title: "Impersonation",
    tag: "Authority Spoofing",
    summary: "Fraudsters pose as police, customs, TRAI, income tax officers, or your company CEO claiming legal trouble or urgent gift-card/wire requests.",
    tip: "Hang up and independently call the agency's verified public helpline before taking any action.",
  },
  {
    title: "Social Engineering",
    tag: "Psychological Manipulation",
    summary: "Uses artificial urgency, fear, scarcity, or excitement to bypass careful verification before you notice inconsistencies.",
    tip: "Pause for 5 minutes whenever a message demands action 'within 2 hours' or 'before midnight'.",
  },
];

export function AwarenessPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Cybersecurity Awareness Center</h1>
        <p className="text-sm text-text-muted">Learn how common digital scams operate and how to report incidents safely.</p>
      </div>

      {/* Indian Cybercrime Reporting Card */}
      <Card className="border-red-500/30 bg-red-500/5">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-red-400">
            <ShieldAlert className="h-5 w-5" /> Official Cybercrime Reporting Resources (India)
          </CardTitle>
          <CardDescription>
            If you have lost money or shared sensitive banking credentials, act immediately through official government channels:
          </CardDescription>
        </CardHeader>
        <CardContent className="grid sm:grid-cols-2 gap-4 text-sm">
          <div className="rounded-lg bg-bg-secondary/80 border border-border-subtle p-4 space-y-1">
            <p className="font-semibold flex items-center gap-2">
              <PhoneCall className="h-4 w-4 text-emerald-400" /> National Financial Cyber Fraud Helpline: 1930
            </p>
            <p className="text-xs text-text-muted">Call 1930 immediately for rapid freeze requests on fraudulent UPI/bank transfers.</p>
          </div>
          <div className="rounded-lg bg-bg-secondary/80 border border-border-subtle p-4 space-y-1">
            <p className="font-semibold flex items-center gap-2">
              <ExternalLink className="h-4 w-4 text-cyan-400" /> National Cyber Crime Reporting Portal
            </p>
            <a
              href="https://cybercrime.gov.in"
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs text-cyan-400 underline"
            >
              https://cybercrime.gov.in
            </a>
            <p className="text-xs text-text-muted">File formal cybercrime complaints with screenshots and transaction IDs.</p>
          </div>
          <div className="sm:col-span-2 flex items-start gap-2 text-xs text-amber-300">
            <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
            <span>
              <strong>Important Disclosure:</strong> FraudLens AI is an independent analysis tool and does{" "}
              <strong>not</strong> automatically submit reports to law enforcement or cybercrime authorities. You must report directly via 1930 or cybercrime.gov.in.
            </span>
          </div>
        </CardContent>
      </Card>

      {/* 9 Educational Cards */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {TOPICS.map((topic) => (
          <Card key={topic.title}>
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <CardTitle className="text-base">{topic.title}</CardTitle>
                <Badge variant="cyan">{topic.tag}</Badge>
              </div>
              <CardDescription className="pt-1 leading-relaxed">{topic.summary}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-3 text-xs text-emerald-200">
                <strong>Defense:</strong> {topic.tip}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
