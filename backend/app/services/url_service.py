import base64
import hashlib
import ipaddress
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import URLReputationCache
from app.schemas.scan import RedFlagItem
from app.utils.sanitizer import has_sensitive_url_tokens, sanitize_url_for_storage

logger = logging.getLogger(__name__)

URL_EXTRACT_RE = re.compile(r"https?://[^\s<>'\"()]+|www\.[^\s<>'\"()]+", re.IGNORECASE)

SUSPICIOUS_TLDS = {
    "top", "xyz", "click", "buzz", "icu", "tk", "ml", "ga", "cf", "gq",
    "work", "shop", "club", "loan", "vip", "live", "online", "site", "support",
}

SUSPICIOUS_URL_KEYWORDS = {
    "login", "signin", "verify", "verification", "kyc", "update", "secure",
    "account", "banking", "wallet", "upi", "refund", "claim", "reward",
    "prize", "lottery", "suspend", "unlock", "password", "otp", "pan", "aadhaar",
}

REDIRECT_PARAMS = {"redirect", "redirect_uri", "next", "url", "return", "return_to", "continue", "dest", "target"}

BRAND_DOMAINS = {
    "sbi": ("sbi.co.in", "onlinesbi.sbi", "yonosbi.com"),
    "hdfc": ("hdfcbank.com", "hdfc.com"),
    "icici": ("icicibank.com",),
    "axis": ("axisbank.com",),
    "paytm": ("paytm.com",),
    "phonepe": ("phonepe.com",),
    "gpay": ("pay.google.com", "google.com"),
    "paypal": ("paypal.com",),
    "amazon": ("amazon.in", "amazon.com"),
    "flipkart": ("flipkart.com",),
    "uidai": ("uidai.gov.in",),
    "incometax": ("incometax.gov.in",),
    "irctc": ("irctc.co.in",),
    "microsoft": ("microsoft.com", "live.com", "office.com"),
    "google": ("google.com", "accounts.google.com"),
}


def extract_urls(text: str) -> List[str]:
    if not text:
        return []
    found = URL_EXTRACT_RE.findall(text)
    cleaned = []
    for item in found:
        trimmed = item.rstrip(".,;:!?)]}")
        if trimmed.lower().startswith("www."):
            trimmed = "http://" + trimmed
        cleaned.append(trimmed)
    return list(dict.fromkeys(cleaned))


def _is_private_or_local_host(hostname: str) -> bool:
    if not hostname:
        return True
    host_l = hostname.lower().strip("[]")
    if host_l in ("localhost", "localhost.localdomain") or host_l.endswith(".local") or host_l.endswith(".internal"):
        return True
    try:
        ip = ipaddress.ip_address(host_l)
        return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast
    except ValueError:
        return False


def analyze_url_lexical(raw_url: str) -> Dict[str, Any]:
    """Perform strictly offline lexical analysis on a URL without fetching or opening it."""
    candidate = raw_url.strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", candidate):
        candidate = "http://" + candidate

    parsed = urlparse(candidate)
    scheme = (parsed.scheme or "http").lower()
    hostname = (parsed.hostname or "").lower()
    path_and_query = f"{parsed.path or ''}?{parsed.query or ''}".lower()

    red_flags: List[RedFlagItem] = []
    evidence: List[str] = []
    score = 0.0

    is_ip = False
    try:
        ipaddress.ip_address(hostname)
        is_ip = True
    except ValueError:
        is_ip = False

    is_private_ip = _is_private_or_local_host(hostname)
    labels = [lbl for lbl in hostname.split(".") if lbl]
    subdomain_count = max(len(labels) - 2, 0)
    tld = labels[-1] if labels else ""
    has_punycode = "xn--" in hostname
    has_userinfo = "@" in (parsed.netloc or "")
    encoding_matches = re.findall(r"%[0-9a-fA-F]{2}", candidate)
    query_dict = parse_qs(parsed.query)
    redirect_hits = [k for k in query_dict.keys() if k.lower() in REDIRECT_PARAMS]
    kw_hits = sorted({kw for kw in SUSPICIOUS_URL_KEYWORDS if kw in hostname or kw in path_and_query})

    if scheme not in ("http", "https"):
        score += 20
        red_flags.append(
            RedFlagItem(
                type="unusual_url_scheme",
                evidence=scheme,
                severity="medium",
                source="url_lexical",
                description=f"Non-standard URL scheme '{scheme}:' detected.",
            )
        )

    if is_ip:
        score += 35
        red_flags.append(
            RedFlagItem(
                type="ip_literal_host",
                evidence=hostname,
                severity="high",
                source="url_lexical",
                description="URL uses a raw IP address instead of a registered domain name.",
            )
        )

    if has_userinfo:
        score += 30
        red_flags.append(
            RedFlagItem(
                type="userinfo_obfuscation",
                evidence=parsed.netloc.split("@")[0] + "@...",
                severity="high",
                source="url_lexical",
                description="URL contains '@' userinfo syntax often used to disguise the real destination host.",
            )
        )

    if has_punycode:
        score += 25
        red_flags.append(
            RedFlagItem(
                type="punycode_domain",
                evidence=hostname,
                severity="high",
                source="url_lexical",
                description="Punycode (xn--) domain detected, which can mask homograph lookalike characters.",
            )
        )

    if subdomain_count >= 3:
        score += 18
        red_flags.append(
            RedFlagItem(
                type="excessive_subdomains",
                evidence=hostname,
                severity="medium",
                source="url_lexical",
                description=f"Domain contains {subdomain_count} nested subdomains, a common phishing evasion pattern.",
            )
        )

    if tld in SUSPICIOUS_TLDS:
        score += 18
        red_flags.append(
            RedFlagItem(
                type="high_abuse_tld",
                evidence=f".{tld}",
                severity="medium",
                source="url_lexical",
                description=f"Top-level domain '.{tld}' is frequently abused in disposable scam campaigns.",
            )
        )

    if len(candidate) > 95:
        score += 10
        evidence.append(f"Long URL ({len(candidate)} chars)")

    if len(encoding_matches) >= 3:
        score += 14
        red_flags.append(
            RedFlagItem(
                type="heavy_url_encoding",
                evidence=f"{len(encoding_matches)} encoded sequences",
                severity="medium",
                source="url_lexical",
                description="Excessive percent-encoding may obscure target path or parameters.",
            )
        )

    if redirect_hits:
        score += 15
        red_flags.append(
            RedFlagItem(
                type="open_redirect_parameter",
                evidence=", ".join(redirect_hits),
                severity="medium",
                source="url_lexical",
                description="URL carries redirect parameters that can bounce users to an untrusted site.",
            )
        )

    if kw_hits:
        kw_score = min(len(kw_hits) * 7.5, 25.0)
        score += kw_score
        red_flags.append(
            RedFlagItem(
                type="suspicious_url_keywords",
                evidence=", ".join(kw_hits[:5]),
                severity="medium" if len(kw_hits) < 3 else "high",
                source="url_lexical",
                description="URL contains high-risk credential, KYC, or payment lure keywords.",
            )
        )

    # Brand impersonation check
    impersonated_brands: List[str] = []
    for brand, official_domains in BRAND_DOMAINS.items():
        if brand in hostname or brand in (parsed.path or "").lower():
            is_official = any(hostname == od or hostname.endswith("." + od) for od in official_domains)
            if not is_official:
                impersonated_brands.append(brand)

    if impersonated_brands:
        score += 32
        red_flags.append(
            RedFlagItem(
                type="brand_impersonation",
                evidence=f"References {', '.join(impersonated_brands)} on {hostname}",
                severity="high",
                source="url_lexical",
                description="URL references a recognized institution or payment brand on an unofficial domain.",
            )
        )

    # HTTPS is never treated as proof of safety
    if scheme == "https":
        evidence.append("Uses HTTPS transport (note: HTTPS encryption does NOT verify site legitimacy).")
    else:
        score += 8
        evidence.append("Uses unencrypted HTTP transport.")

    features = {
        "sanitized_url": sanitize_url_for_storage(candidate),
        "scheme": scheme,
        "hostname": hostname,
        "url_length": len(candidate),
        "is_ip_address": is_ip,
        "is_private_or_local": is_private_ip,
        "subdomain_count": subdomain_count,
        "tld": tld,
        "has_punycode": has_punycode,
        "has_userinfo": has_userinfo,
        "encoding_count": len(encoding_matches),
        "redirect_params": redirect_hits,
        "suspicious_keywords": kw_hits,
        "impersonated_brands": impersonated_brands,
        "uses_https": scheme == "https",
    }

    return {
        "lexical_score": round(min(score, 100.0), 2),
        "features": features,
        "red_flags": red_flags,
        "evidence": evidence,
        "sensitive_or_private": is_private_ip or has_sensitive_url_tokens(candidate),
    }


async def lookup_virustotal_reputation(
    raw_url: str,
    db: Optional[AsyncSession],
    *,
    allow_external: bool = False,
) -> Dict[str, Any]:
    """
    Query VirusTotal URL reputation safely via fixed API endpoint with DB caching.
    Never submits private/local URLs or URLs containing auth tokens/secrets.
    """
    settings = get_settings()
    lexical = analyze_url_lexical(raw_url)
    sanitized = lexical["features"]["sanitized_url"]

    if lexical["sensitive_or_private"]:
        return {
            "checked": False,
            "status": "skipped_sensitive_or_private",
            "reason": "URL appears to be private/local or contains authentication tokens/secrets; skipped external reputation submission.",
            "reputation_score": None,
            "sanitized_url": sanitized,
        }

    if not allow_external:
        return {
            "checked": False,
            "status": "consent_not_granted",
            "reason": "External URL reputation lookup disabled by user privacy settings.",
            "reputation_score": None,
            "sanitized_url": sanitized,
        }

    if not settings.VIRUSTOTAL_API_KEY:
        return {
            "checked": False,
            "status": "degraded_no_api_key",
            "reason": "VirusTotal API key is not configured; using offline lexical URL analysis.",
            "reputation_score": None,
            "sanitized_url": sanitized,
        }

    url_hash = hashlib.sha256(sanitized.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)

    # Check cache first
    if db is not None:
        cached_q = await db.execute(select(URLReputationCache).where(URLReputationCache.url_hash == url_hash))
        cached = cached_q.scalar_one_or_none()
        if cached:
            exp = cached.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp > now:
                return {**cached.reputation_result, "cached": True}

    url_id = base64.urlsafe_b64encode(sanitized.encode("utf-8")).decode("ascii").rstrip("=")
    endpoint = f"https://www.virustotal.com/api/v3/urls/{url_id}"
    headers = {"x-apikey": settings.VIRUSTOTAL_API_KEY}

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(8.0)) as client:
            resp = await client.get(endpoint, headers=headers)
            if resp.status_code == 404:
                # Submit URL for analysis if not previously indexed
                submit_resp = await client.post(
                    "https://www.virustotal.com/api/v3/urls",
                    headers=headers,
                    data={"url": sanitized},
                )
                if submit_resp.status_code not in (200, 201):
                    return {
                        "checked": False,
                        "status": f"vt_http_{submit_resp.status_code}",
                        "reason": "VirusTotal submission did not succeed; falling back to lexical analysis.",
                        "reputation_score": None,
                        "sanitized_url": sanitized,
                    }
                return {
                    "checked": True,
                    "status": "submitted_pending",
                    "reason": "URL submitted to VirusTotal for indexing; vendor counts not yet finalized.",
                    "reputation_score": None,
                    "sanitized_url": sanitized,
                }

            if resp.status_code != 200:
                return {
                    "checked": False,
                    "status": f"vt_http_{resp.status_code}",
                    "reason": "VirusTotal API returned an error; falling back to lexical analysis.",
                    "reputation_score": None,
                    "sanitized_url": sanitized,
                }

            data = resp.json()
            stats = data.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
            malicious = int(stats.get("malicious", 0))
            suspicious = int(stats.get("suspicious", 0))
            harmless = int(stats.get("harmless", 0))
            undetected = int(stats.get("undetected", 0))
            total = max(malicious + suspicious + harmless + undetected, 1)

            vt_score = min(100.0, round((malicious * 18.0) + (suspicious * 8.0), 2))
            result = {
                "checked": True,
                "status": "ok",
                "malicious_votes": malicious,
                "suspicious_votes": suspicious,
                "harmless_votes": harmless,
                "undetected_votes": undetected,
                "total_engines": total,
                "reputation_score": vt_score,
                "sanitized_url": sanitized,
                "cached": False,
            }

            if db is not None:
                existing = (
                    await db.execute(select(URLReputationCache).where(URLReputationCache.url_hash == url_hash))
                ).scalar_one_or_none()
                expires_at = now + timedelta(hours=24)
                if existing:
                    existing.reputation_result = result
                    existing.checked_at = now
                    existing.expires_at = expires_at
                else:
                    db.add(
                        URLReputationCache(
                            url_hash=url_hash,
                            reputation_result=result,
                            checked_at=now,
                            expires_at=expires_at,
                        )
                    )
                await db.flush()

            return result
    except Exception as exc:
        logger.warning("VirusTotal lookup failed: %s", type(exc).__name__)
        return {
            "checked": False,
            "status": "vt_request_failed",
            "reason": "VirusTotal service unreachable; falling back to local lexical URL analysis.",
            "reputation_score": None,
            "sanitized_url": sanitized,
        }
