import { useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  CreditCard,
  FileSearch,
  Globe,
  Lock,
  Mail,
  MessageSquareWarning,
  QrCode,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Briefcase,
} from "lucide-react";
import { Logo } from "@/components/Logo";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const EXAMPLE_SAMPLES = [
  {
    id: "kyc",
    label: "Fake Bank KYC SMS",
    channel: "Text / SMS",
    content:
      "URGENT: Your SBI YONO account will be suspended within 2 hours due to incomplete KYC. Update PAN & OTP immediately at http://sbi-kyc-verify-help.top/login",
    riskScore: 89,
    riskLevel: "high",
    category: "fake_kyc",
    redFlags: [
      "Artificial 2-hour suspension urgency",
      "Lookalike non-official domain (.top TLD)",
      "Requests sensitive KYC/OTP verification via external link",
    ],
  },
  {
    id: "job",
    label: "Fake Remote Job Offer",
    channel: "Job Offer",
    content:
      "Congratulations! Selected for Data Entry Work-From-Home at Rs 45,000/month. Guaranteed joining today. Pay refundable Rs 1,999 registration & laptop security fee on WhatsApp.",
    riskScore: 84,
    riskLevel: "high",
    category: "job_scam",
    redFlags: [
      "Upfront registration / security deposit demanded",
      "Guaranteed job without formal interview",
      "Unofficial recruitment channel (WhatsApp)",
    ],
  },
  {
    id: "legit",
    label: "Standard Delivery Notification",
    channel: "Text / SMS",
    content:
      "Your order #408-9214451 is out for delivery today. Share delivery code 4821 only with the delivery executive at your doorstep. Track via the official app.",
    riskScore: 11,
    riskLevel: "low",
    category: "legitimate",
    redFlags: [],
  },
];

const MODULES = [
  {
    title: "Text & SMS Scanner",
    desc: "Detects lottery traps, fake KYC deadlines, OTP theft, delivery spoofing, and bank impersonation.",
    icon: MessageSquareWarning,
  },
  {
    title: "Email Phishing Analyzer",
    desc: "Inspects sender domain anomalies, reply-to mismatches, display-name spoofing, and credential lures.",
    icon: Mail,
  },
  {
    title: "Website URL Intelligence",
    desc: "Extracts lexical risk signals, punycode, redirect params, and optional VirusTotal reputation without visiting links.",
    icon: Globe,
  },
  {
    title: "Job Offer Verifier",
    desc: "Flags advance-fee registration scams, fake security deposits, unrealistic salaries, and WhatsApp-only recruiters.",
    icon: Briefcase,
  },
  {
    title: "Screenshot OCR Scanner",
    desc: "Extracts text from uploaded PNG/JPEG/WEBP screenshots with editable review and immediate file cleanup.",
    icon: FileSearch,
  },
  {
    title: "UPI & Payment Guard",
    desc: "Identifies collect-request tricks, fake cashback/refund lures, and reminds users that receiving money never needs a PIN.",
    icon: CreditCard,
  },
  {
    title: "QR Code Inspector",
    desc: "Safely decodes URL, UPI payment URI, and text QR payloads before you scan with a banking or camera app.",
    icon: QrCode,
  },
];

const FAQS = [
  {
    q: "Does FraudLens AI guarantee that a low-risk message is 100% safe?",
    a: "No. Risk scores are decision-support indicators combining machine learning, cybersecurity rules, and optional AI reasoning. Always verify sensitive financial or identity requests through official channels.",
  },
  {
    q: "Are my uploaded screenshots or private messages stored permanently?",
    a: "No. Uploaded screenshots are processed temporarily and deleted immediately after analysis. Scan history storage is opt-in and PII such as phone numbers, OTPs, and card numbers are redacted before retention.",
  },
  {
    q: "Does the platform work if external APIs like Gemini or VirusTotal are unavailable?",
    a: "Yes. FraudLens AI runs a local Scikit-learn model, deterministic cybersecurity rule engine, lexical URL analyzer, Tesseract OCR, and OpenCV QR decoder, and clearly discloses any degraded components.",
  },
  {
    q: "Does FraudLens AI automatically report scams to cybercrime authorities?",
    a: "No. We provide verified guidance and direct links to India's National Cyber Crime Reporting Portal (cybercrime.gov.in) and helpline 1930 so you can file official reports yourself.",
  },
];

export function LandingPage() {
  const [selectedExample, setSelectedExample] = useState(EXAMPLE_SAMPLES[0]);

  return (
    <div className="min-h-screen bg-bg-main text-text-primary grid-backdrop">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-border-subtle bg-bg-main/85 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Logo />
          <nav className="hidden md:flex items-center gap-6 text-sm text-text-muted">
            <a href="#modules" className="hover:text-text-primary transition-colors">Modules</a>
            <a href="#how-it-works" className="hover:text-text-primary transition-colors">How It Works</a>
            <a href="#privacy" className="hover:text-text-primary transition-colors">Privacy</a>
            <a href="#faq" className="hover:text-text-primary transition-colors">FAQ</a>
          </nav>
          <div className="flex items-center gap-2.5">
            <Button variant="ghost" asChild>
              <Link to="/login">Sign In</Link>
            </Button>
            <Button asChild>
              <Link to="/register">Get Started</Link>
            </Button>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16 pb-20">
        <div className="grid lg:grid-cols-12 gap-10 items-center">
          <motion.div
            initial={{ opacity: 0.92, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
            className="lg:col-span-7 space-y-6"
          >
            <Badge variant="cyan" className="px-3 py-1 text-xs">
              <Sparkles className="h-3.5 w-3.5" />
              Hybrid ML + Cybersecurity Rules + Gemini Contextual Intelligence
            </Badge>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.1]">
              Think Before You Click.{" "}
              <span className="bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
                Detect Scams Early.
              </span>
            </h1>
            <p className="text-lg text-text-muted max-w-2xl leading-relaxed">
              FraudLens AI helps you inspect suspicious SMS messages, phishing emails, deceptive URLs, fake job offers,
              UPI payment lures, QR codes, and screenshots with transparent, explainable evidence.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Button size="lg" asChild>
                <Link to="/register">
                  Get Started <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button size="lg" variant="secondary" asChild>
                <Link to="/scanner">Analyze Now</Link>
              </Button>
            </div>
            <div className="flex flex-wrap items-center gap-6 pt-4 text-xs text-text-muted">
              <span className="inline-flex items-center gap-1.5">
                <Lock className="h-3.5 w-3.5 text-emerald-400" /> Opt-in encrypted history
              </span>
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" /> Never opens suspicious links
              </span>
              <span className="inline-flex items-center gap-1.5">
                <AlertTriangle className="h-3.5 w-3.5 text-cyan-400" /> Transparent confidence & limits
              </span>
            </div>
          </motion.div>

          {/* Interactive Example Analysis */}
          <motion.div
            initial={{ opacity: 0.92, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.25 }}
            className="lg:col-span-5"
          >
            <Card className="border-emerald-500/25 shadow-glass">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between gap-2">
                  <Badge variant="neutral">Interactive Example</Badge>
                  <span className="text-[11px] text-text-muted">Illustrative sample output</span>
                </div>
                <CardTitle className="pt-2">Try an Example Threat Check</CardTitle>
                <CardDescription>Select a sample scenario to preview how FraudLens AI explains findings.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex flex-wrap gap-2">
                  {EXAMPLE_SAMPLES.map((sample) => (
                    <button
                      key={sample.id}
                      type="button"
                      onClick={() => setSelectedExample(sample)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                        selectedExample.id === sample.id
                          ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
                          : "bg-bg-secondary/60 text-text-muted border-border-subtle hover:text-text-primary"
                      }`}
                    >
                      {sample.label}
                    </button>
                  ))}
                </div>

                <div className="rounded-lg bg-bg-main/80 border border-border-subtle p-3 text-xs font-mono text-text-primary leading-relaxed">
                  {selectedExample.content}
                </div>

                <div className="flex items-center justify-between rounded-lg bg-bg-secondary/80 border border-border-subtle p-3">
                  <div>
                    <p className="text-[11px] uppercase tracking-wider text-text-muted">Example Risk Score</p>
                    <p className="text-2xl font-bold">
                      {selectedExample.riskScore}
                      <span className="text-sm font-normal text-text-muted"> / 100</span>
                    </p>
                  </div>
                  <Badge variant={selectedExample.riskLevel === "high" ? "high" : "low"} className="text-xs px-3 py-1">
                    {selectedExample.riskLevel === "high" ? (
                      <>
                        <ShieldAlert className="h-3.5 w-3.5" /> High Risk
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="h-3.5 w-3.5" /> Low Risk
                      </>
                    )}
                  </Badge>
                </div>

                {selectedExample.redFlags.length > 0 ? (
                  <ul className="space-y-1.5 text-xs text-text-muted">
                    {selectedExample.redFlags.map((flag) => (
                      <li key={flag} className="flex items-start gap-2">
                        <AlertTriangle className="h-3.5 w-3.5 text-amber-400 shrink-0 mt-0.5" />
                        <span>{flag}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-emerald-400 flex items-center gap-1.5">
                    <CheckCircle2 className="h-3.5 w-3.5" /> No coercive urgency, advance-fee demand, or lookalike URL detected.
                  </p>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </div>
      </section>

      {/* Modules */}
      <section id="modules" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-border-subtle">
        <div className="max-w-2xl mb-10">
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight">7 Specialized Detection Modules</h2>
          <p className="text-text-muted mt-2">
            Every channel attackers use requires tailored lexical, contextual, and payment-safety checks.
          </p>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {MODULES.map((m) => {
            const Icon = m.icon;
            return (
              <Card key={m.title} className="hover:border-emerald-500/35 transition-colors">
                <CardHeader>
                  <div className="h-10 w-10 rounded-lg bg-emerald-500/10 border border-emerald-500/25 flex items-center justify-center mb-2">
                    <Icon className="h-5 w-5 text-emerald-400" />
                  </div>
                  <CardTitle>{m.title}</CardTitle>
                  <CardDescription>{m.desc}</CardDescription>
                </CardHeader>
              </Card>
            );
          })}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-border-subtle">
        <div className="max-w-2xl mb-10">
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight">How the Hybrid Engine Works</h2>
          <p className="text-text-muted mt-2">
            Transparent multi-signal scoring that works offline locally and enriches with AI when consented.
          </p>
        </div>
        <div className="grid md:grid-cols-4 gap-5">
          {[
            { step: "01", title: "Sanitize & Extract", text: "PII is redacted, OCR/QR payloads are extracted safely, and URLs are parsed without network fetching." },
            { step: "02", title: "ML + Rule Analysis", text: "Trained TF-IDF + Logistic Regression model and deterministic cybersecurity heuristics score indicators." },
            { step: "03", title: "Optional External Intel", text: "With your consent, redacted text is analyzed by Gemini and public URLs checked via VirusTotal." },
            { step: "04", title: "Weighted Risk Report", text: "Available component scores are normalized, red flags highlighted, and PDF safety reports generated." },
          ].map((item) => (
            <Card key={item.step}>
              <CardHeader>
                <span className="text-xs font-mono font-semibold text-cyan-400">STEP {item.step}</span>
                <CardTitle>{item.title}</CardTitle>
                <CardDescription>{item.text}</CardDescription>
              </CardHeader>
            </Card>
          ))}
        </div>
      </section>

      {/* Privacy & Security */}
      <section id="privacy" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-border-subtle">
        <Card className="border-cyan-500/25">
          <CardContent className="p-8 grid md:grid-cols-2 gap-8 items-center">
            <div className="space-y-3">
              <Badge variant="cyan">Privacy-First Architecture</Badge>
              <h2 className="text-2xl font-bold">Built with Strict Security Boundaries</h2>
              <p className="text-sm text-text-muted leading-relaxed">
                FraudLens AI uses Argon2 password hashing, short-lived JWT access tokens, rotating HttpOnly refresh
                sessions, SSRF-safe URL analysis, and automatic PII redaction before external AI calls or persistence.
              </p>
            </div>
            <ul className="space-y-2.5 text-sm text-text-muted">
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" /> Scan history saving is opt-in by default</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" /> Screenshots are deleted immediately after OCR</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" /> Private/auth-token URLs are never sent to VirusTotal</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" /> Full account & scan deletion available anytime</li>
            </ul>
          </CardContent>
        </Card>
      </section>

      {/* FAQ */}
      <section id="faq" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 border-t border-border-subtle">
        <h2 className="text-2xl sm:text-3xl font-bold tracking-tight mb-8">Frequently Asked Questions</h2>
        <div className="grid md:grid-cols-2 gap-5">
          {FAQS.map((item) => (
            <Card key={item.q}>
              <CardHeader>
                <CardTitle className="text-base">{item.q}</CardTitle>
                <CardDescription className="pt-1 leading-relaxed">{item.a}</CardDescription>
              </CardHeader>
            </Card>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border-subtle bg-bg-secondary/60 py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-text-muted">
          <Logo />
          <div className="flex items-center gap-5">
            <Link to="/awareness" className="hover:text-text-primary">Awareness Center</Link>
            <Link to="/scanner" className="hover:text-text-primary">Scanner</Link>
            <Link to="/login" className="hover:text-text-primary">Sign In</Link>
          </div>
          <p>Detect. Understand. Stay Protected. • Decision-support only.</p>
        </div>
      </footer>
    </div>
  );
}
