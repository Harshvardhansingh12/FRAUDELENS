import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

SENSITIVE_QUERY_KEYS = {
    "token",
    "access_token",
    "refresh_token",
    "auth",
    "apikey",
    "api_key",
    "key",
    "secret",
    "password",
    "passwd",
    "pwd",
    "session",
    "sessionid",
    "sid",
    "code",
    "otp",
    "pin",
    "signature",
    "sig",
}

_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4,5}(?!\w)")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_AADHAAR_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
_OTP_RE = re.compile(r"(?i)\b(otp|one[- ]?time[- ]?password|verification\s+code|pin|cvv)\b(\s*(?:is|:|-|=)?\s*)(\d{3,8})\b")


def redact_pii(text: str, *, redact_emails: bool = True, redact_phones: bool = True) -> str:
    """Redact personal identifiers, OTPs, card numbers, and secrets before logging or external AI calls."""
    if not text:
        return ""
    cleaned = text
    cleaned = _OTP_RE.sub(r"\1\2[REDACTED_CODE]", cleaned)
    cleaned = _PAN_RE.sub("[REDACTED_PAN]", cleaned)
    cleaned = _AADHAAR_RE.sub("[REDACTED_ID]", cleaned)
    cleaned = _CARD_RE.sub("[REDACTED_CARD]", cleaned)
    if redact_emails:
        cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    if redact_phones:
        cleaned = _PHONE_RE.sub(lambda m: "[REDACTED_PHONE]" if sum(c.isdigit() for c in m.group(0)) >= 8 else m.group(0), cleaned)
    return cleaned


def sanitize_url_for_storage(raw_url: str) -> str:
    """Strip userinfo and sensitive query params from URLs before storing or external lookup."""
    try:
        parsed = urlparse(raw_url.strip())
        if not parsed.scheme or not parsed.netloc:
            return raw_url.strip()[:500]
        # Strip userinfo (user:pass@host)
        netloc = parsed.netloc.split("@")[-1]
        query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
        redacted_pairs = [
            (k, "[REDACTED]" if k.lower() in SENSITIVE_QUERY_KEYS else v)
            for k, v in query_pairs
        ]
        new_query = urlencode(redacted_pairs)
        return urlunparse((parsed.scheme, netloc, parsed.path, parsed.params, new_query, ""))[:1000]
    except Exception:
        return raw_url.strip()[:500]


def has_sensitive_url_tokens(raw_url: str) -> bool:
    """Detect whether a URL carries authentication credentials, tokens, or private parameters."""
    try:
        parsed = urlparse(raw_url.strip())
        if "@" in parsed.netloc:
            return True
        for k, _ in parse_qsl(parsed.query, keep_blank_values=True):
            if k.lower() in SENSITIVE_QUERY_KEYS:
                return True
        lowered_path = parsed.path.lower()
        if any(seg in lowered_path for seg in ("/reset-password", "/verify-email", "/oauth", "/auth/callback", "/magic-link")):
            return True
        return False
    except Exception:
        return True


def sanitize_preview(text: str, max_length: int = 800) -> str:
    """Create a PII-redacted, bounded preview suitable for database retention when history is enabled."""
    redacted = redact_pii(text, redact_emails=False, redact_phones=True)
    redacted = re.sub(r"\s+", " ", redacted).strip()
    if len(redacted) > max_length:
        return redacted[: max_length - 3] + "..."
    return redacted
