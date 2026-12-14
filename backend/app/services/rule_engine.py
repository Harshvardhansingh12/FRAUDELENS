import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from app.schemas.scan import RedFlagItem
from app.services.url_service import analyze_url_lexical, extract_urls

FREE_EMAIL_PROVIDERS = {
    "gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "proton.me",
    "protonmail.com", "rediffmail.com", "yandex.com", "mail.com", "aol.com",
}

AUTHORITATIVE_BRANDS = (
    "sbi", "hdfc", "icici", "axis", "rbi", "uidai", "aadhaar", "income tax",
    "amazon", "flipkart", "paytm", "phonepe", "google pay", "gpay", "paypal",
    "microsoft", "apple", "fedex", "dhl", "india post", "trai", "sebi", "tcs", "infosys",
)


@dataclass
class RuleAnalysisResult:
    score: float
    scam_category: str
    red_flags: List[RedFlagItem] = field(default_factory=list)
    highlighted_phrases: List[str] = field(default_factory=list)
    evidence: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)
    critical_escalation: bool = False
    critical_reason: str = ""
    extracted_urls: List[str] = field(default_factory=list)
    url_lexical_score: Optional[float] = None


def _match_patterns(
    text: str,
    patterns: List[Tuple[str, str, str, float, str]],
    seen_types: set,
    red_flags: List[RedFlagItem],
    highlighted: List[str],
) -> float:
    added = 0.0
    for flag_type, regex, severity, weight, desc in patterns:
        match = re.search(regex, text, re.IGNORECASE)
        if match and flag_type not in seen_types:
            seen_types.add(flag_type)
            snippet = match.group(0).strip()
            highlighted.append(snippet)
            red_flags.append(
                RedFlagItem(
                    type=flag_type,
                    evidence=snippet[:160],
                    severity=severity,  # type: ignore[arg-type]
                    source="rule_engine",
                    description=desc,
                )
            )
            added += weight
    return added


def analyze_text_rules(text: str, *, scan_type: str = "text") -> RuleAnalysisResult:
    red_flags: List[RedFlagItem] = []
    highlighted: List[str] = []
    evidence: List[str] = []
    recommendations: List[str] = []
    limitations: List[str] = []
    seen_types: set = set()

    score = 0.0
    category_votes: Dict[str, float] = {}

    def vote(cat: str, pts: float) -> None:
        category_votes[cat] = category_votes.get(cat, 0.0) + pts

    # 1. Credential / OTP / UPI PIN traps (critical indicators)
    cred_patterns = [
        ("otp_request", r"\b(?:share|enter|send|submit|verify|provide)\b[^.!?\n]{0,30}\b(?:otp|one[- ]time[- ]password|cvv|atm pin)\b", "critical", 38.0, "Requests sensitive OTP, CVV, or ATM PIN."),
        ("upi_pin_trap", r"\b(?:enter|type|share|put|daalo|dalo)\b[^.!?\n]{0,35}\b(?:upi\s*pin|mpin)\b", "critical", 42.0, "Requests UPI PIN — you NEVER need a UPI PIN to receive money."),
        ("collect_request_trick", r"\b(?:accept|approve|click)\b[^.!?\n]{0,35}\b(?:collect\s*request|payment\s*request)\b", "high", 32.0, "Collect request manipulation: approving a collect request debits your account."),
    ]
    pts = _match_patterns(text, cred_patterns, seen_types, red_flags, highlighted)
    score += pts
    if pts:
        vote("upi_scam" if "upi_pin_trap" in seen_types or "collect_request_trick" in seen_types else "otp_fraud", pts)

    # 2. Fake KYC / account suspension
    kyc_patterns = [
        ("fake_kyc_pressure", r"\b(?:kyc|pan|aadhaar|aadhar|sim)\b[^.!?\n]{0,40}\b(?:expired|incomplete|update|deactivat|suspend|block|band)\b", "high", 32.0, "Threatens account/SIM suspension over urgent KYC update."),
        ("account_block_threat", r"\b(?:account|card|netbanking|electricity|power|connection|sim)\b[^.!?\n]{0,35}\b(?:suspended|blocked|deactivated|disconnected|band ho jayega|kat diya jayega)\b", "high", 28.0, "Uses fear of imminent service disconnection or account freeze."),
    ]
    pts = _match_patterns(text, kyc_patterns, seen_types, red_flags, highlighted)
    score += pts
    if pts:
        vote("fake_kyc", pts)

    # 3. Lottery / reward / cashback / refund scams
    reward_patterns = [
        ("lottery_prize_lure", r"\b(?:lottery|jackpot|kbc|lucky\s*draw|won|winner|jeeta)\b[^.!?\n]{0,40}\b(?:rs\.?|inr|₹|\$|lakh|crore|prize|inaam)\b", "high", 32.0, "Unsolicited lottery or prize winning claim."),
        ("cashback_refund_lure", r"\b(?:cashback|refund|reward)\b[^.!?\n]{0,45}\b(?:claim|pending|upi|qr|collect|expired|pin|otp)\b", "high", 26.0, "Fake cashback or refund lure tied to payment/credential action."),
    ]
    pts = _match_patterns(text, reward_patterns, seen_types, red_flags, highlighted)
    score += pts
    if pts:
        vote("upi_scam" if "cashback_refund_lure" in seen_types else "lottery_scam", pts)

    # 4. Advance fee / job scam indicators
    job_patterns = [
        ("advance_fee_demand", r"\b(?:registration\s*fee|security\s*deposit|processing\s*fee|training\s*kit\s*fee|id\s*card\s*charge|activation\s*charge|advance\s*fee|शुल्क)\b", "critical", 40.0, "Demands upfront registration, deposit, or processing payment."),
        ("guaranteed_job_or_income", r"\b(?:guaranteed\s*(?:job|placement|income|profit|return)|zero\s*skills?\s*needed|without\s*interview|earn\s*(?:rs\.?|₹|\$)?\s*\d[\d,]*\s*(?:daily|per\s*day|weekly))\b", "high", 26.0, "Promises guaranteed employment or unrealistic daily income."),
        ("unofficial_channel", r"\b(?:whatsapp|telegram)\b[^.!?\n]{0,45}\b(?:hr|job|task|vip|deposit|fee|joining|group)\b", "medium", 16.0, "Directs recruitment or financial onboarding to unverified messaging apps."),
        ("confidential_doc_request", r"\b(?:send|share|submit)\b[^.!?\n]{0,40}\b(?:aadhaar|pan\s*card|bank\s*account|passbook|selfie)\b", "high", 22.0, "Requests sensitive identity or banking documents prematurely."),
    ]
    pts = _match_patterns(text, job_patterns, seen_types, red_flags, highlighted)
    score += pts
    if pts:
        vote("job_scam" if ("advance_fee_demand" in seen_types or "guaranteed_job_or_income" in seen_types) else "investment_scam", pts)

    # 5. Investment / double-money / delivery scams
    invest_patterns = [
        ("investment_guaranteed_return", r"\b(?:double\s*your\s*(?:money|investment)|300%\s*profit|risk[- ]?free|insider\s*tip|vip\s*crypto\s*signals)\b", "high", 34.0, "Unrealistic risk-free or guaranteed high-return investment claim."),
        ("delivery_customs_fee", r"\b(?:parcel|package|delivery|india\s*post|customs)\b[^.!?\n]{0,45}\b(?:incomplete\s*address|re-?delivery|customs\s*fee|pay\s*(?:rs\.?|₹)?\s*\d+)\b", "high", 26.0, "Fake courier/delivery fee request."),
    ]
    pts = _match_patterns(text, invest_patterns, seen_types, red_flags, highlighted)
    score += pts
    if pts:
        vote("investment_scam" if "investment_guaranteed_return" in seen_types else "phishing", pts)

    # 6. Urgency / pressure language (moderate signal on its own)
    urg_patterns = [
        ("artificial_urgency", r"\b(?:within\s*\d+\s*(?:hours?|minutes?|hrs?)|immediately|act\s*now|today\s*only|final\s*notice|before\s*midnight|turant|abhi\s*karein|तुरंत)\b", "medium", 14.0, "Creates artificial time pressure to rush decision-making."),
    ]
    pts = _match_patterns(text, urg_patterns, seen_types, red_flags, highlighted)
    score += pts

    # 7. Extract and lexically analyze embedded URLs (without double counting)
    urls = extract_urls(text)
    url_lex_score: Optional[float] = None
    if urls:
        max_url_res = max((analyze_url_lexical(u) for u in urls), key=lambda r: r["lexical_score"])
        url_lex_score = max_url_res["lexical_score"]
        for rf in max_url_res["red_flags"]:
            if rf.type not in seen_types:
                seen_types.add(rf.type)
                red_flags.append(rf)
        # Blend URL lexical signal conservatively to avoid double counting
        score += min(url_lex_score * 0.45, 35.0)
        evidence.extend(max_url_res["evidence"])
        if url_lex_score >= 30:
            vote("phishing", url_lex_score * 0.5)

    critical_escalation = any(rf.severity == "critical" for rf in red_flags)
    critical_reason = ""
    if critical_escalation:
        critical_types = [rf.type for rf in red_flags if rf.severity == "critical"]
        critical_reason = f"Critical fraud indicator(s) detected: {', '.join(critical_types)}."

    if category_votes:
        scam_category = max(category_votes.items(), key=lambda kv: kv[1])[0]
    elif score >= 30:
        scam_category = f"{scan_type}_suspicious"
    else:
        scam_category = "legitimate"

    # Build targeted safety recommendations
    if score >= 30 or critical_escalation:
        recommendations.extend([
            "Do NOT click links, download attachments, or transfer any money.",
            "Verify independently using the organization's official website or app—never the contact details in the message.",
        ])
        if scam_category == "upi_scam" or "upi_pin_trap" in seen_types:
            recommendations.append("Remember: You NEVER need to enter your UPI PIN or approve a collect request to receive money.")
        if scam_category == "job_scam":
            recommendations.append("Legitimate employers do not charge registration fees, laptop deposits, or training charges.")
        recommendations.append("In India, report financial cyber fraud via helpline 1930 or cybercrime.gov.in (reports are not auto-submitted).")
    else:
        recommendations.append("No high-risk rule patterns matched, but always double-check sender identity before sharing data or funds.")

    if not urls and scan_type in ("text", "email"):
        limitations.append("No URLs detected in text; external URL reputation checks were not applicable.")

    return RuleAnalysisResult(
        score=round(min(score, 100.0), 2),
        scam_category=scam_category,
        red_flags=red_flags,
        highlighted_phrases=list(dict.fromkeys(highlighted))[:12],
        evidence=list(dict.fromkeys(evidence)),
        recommendations=list(dict.fromkeys(recommendations)),
        limitations=limitations,
        critical_escalation=critical_escalation,
        critical_reason=critical_reason,
        extracted_urls=urls,
        url_lexical_score=url_lex_score,
    )


def analyze_email_rules(
    *,
    subject: str,
    sender: str,
    body: str,
    reply_to: Optional[str] = None,
    headers: Optional[str] = None,
) -> RuleAnalysisResult:
    combined = f"Subject: {subject}\nFrom: {sender}\n{body}"
    base = analyze_text_rules(combined, scan_type="email")
    extra_score = 0.0

    # Parse sender display name vs email domain
    sender_lower = sender.strip().lower()
    email_match = re.search(r"([A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,}))", sender_lower)
    sender_email = email_match.group(1) if email_match else sender_lower
    sender_domain = email_match.group(2) if email_match else ""
    display_part = sender_lower.replace(sender_email, "").strip(" <>\"'")

    if sender_domain in FREE_EMAIL_PROVIDERS:
        # Check if display name or subject/body impersonates a bank/gov/enterprise brand
        brand_hit = next((b for b in AUTHORITATIVE_BRANDS if b in display_part or b in subject.lower()), None)
        if brand_hit:
            extra_score += 34.0
            base.red_flags.append(
                RedFlagItem(
                    type="display_name_impersonation",
                    evidence=f"Claims '{brand_hit}' via free provider '{sender_domain}'",
                    severity="high",
                    source="email_rules",
                    description="Sender claims an institutional identity while mailing from a public webmail domain.",
                )
            )

    if reply_to and "@" in reply_to:
        rt_match = re.search(r"([A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,}))", reply_to.lower())
        rt_domain = rt_match.group(2) if rt_match else ""
        if sender_domain and rt_domain and sender_domain != rt_domain:
            extra_score += 24.0
            base.red_flags.append(
                RedFlagItem(
                    type="reply_to_mismatch",
                    evidence=f"From @{sender_domain} vs Reply-To @{rt_domain}",
                    severity="high",
                    source="email_rules",
                    description="Reply-To domain differs from the visible From domain.",
                )
            )

    # Header authentication honesty: never claim SPF/DKIM/DMARC unless evidence is present
    if not headers or not headers.strip():
        base.limitations.append(
            "Full email headers were not provided; SPF, DKIM, and DMARC authentication could not be verified."
        )
    else:
        hdr_lower = headers.lower()
        has_auth = any(k in hdr_lower for k in ("authentication-results", "spf=", "dkim=", "dmarc="))
        if not has_auth:
            base.limitations.append(
                "Provided headers lack Authentication-Results/SPF/DKIM/DMARC records; sender authenticity remains unverified."
            )
        else:
            if re.search(r"(spf|dkim|dmarc)=(fail|softfail|temperror|permerror)", hdr_lower):
                extra_score += 28.0
                base.red_flags.append(
                    RedFlagItem(
                        type="email_auth_failure",
                        evidence="SPF/DKIM/DMARC failure found in supplied headers",
                        severity="high",
                        source="email_rules",
                        description="Supplied email headers report failed sender authentication checks.",
                    )
                )
            else:
                base.evidence.append("Supplied headers include Authentication-Results text (note: header text is user-supplied).")

    base.score = round(min(base.score + extra_score, 100.0), 2)
    if base.score >= 30 and base.scam_category == "legitimate":
        base.scam_category = "phishing"
    return base


def analyze_upi_uri(uri: str) -> Dict[str, Any]:
    """Safely parse a upi://pay URI without initiating any payment."""
    parsed = urlparse(uri.strip())
    params = parse_qs(parsed.query)
    pa = params.get("pa", [""])[0]
    pn = params.get("pn", [""])[0]
    am = params.get("am", [""])[0]
    tn = params.get("tn", [""])[0]
    mode = params.get("mode", [""])[0]

    red_flags: List[RedFlagItem] = []
    score = 15.0  # Base caution for unsolicited QR payment URIs
    if not pa or "@" not in pa:
        score += 20.0
        red_flags.append(
            RedFlagItem(
                type="malformed_upi_id",
                evidence=pa or "(missing pa)",
                severity="medium",
                source="upi_parser",
                description="UPI payload is missing a valid VPA handle.",
            )
        )
    if am:
        red_flags.append(
            RedFlagItem(
                type="prefilled_upi_amount",
                evidence=f"Amount={am}",
                severity="medium",
                source="upi_parser",
                description="QR code pre-fills a debit amount. Scanning & entering PIN sends money—it cannot credit you.",
            )
        )
        score += 18.0
    if tn and any(w in tn.lower() for w in ("refund", "cashback", "prize", "lottery", "kyc", "verify")):
        score += 35.0
        red_flags.append(
            RedFlagItem(
                type="deceptive_upi_note",
                evidence=tn,
                severity="high",
                source="upi_parser",
                description="UPI note references cashback/refund/KYC—strong indicator of a QR payment scam.",
            )
        )
    return {
        "payee_vpa": pa,
        "payee_name": pn,
        "amount": am,
        "note": tn,
        "mode": mode,
        "score": min(score, 100.0),
        "red_flags": red_flags,
        "limitations": ["UPI VPA identity is NOT verified against an authorized banking directory."],
    }
