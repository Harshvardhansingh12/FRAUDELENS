import re
import unicodedata
from typing import Iterable, List

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import MaxAbsScaler

URL_REGEX = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_REGEX = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4,5}(?!\w)")
CURRENCY_REGEX = re.compile(r"(?:₹|\$|€|£|\b(?:inr|rs\.?|rupees|usd)\b)", re.IGNORECASE)

SUSPICIOUS_KEYWORDS = (
    "kyc", "suspended", "blocked", "lottery", "winner", "prize", "jackpot",
    "claim", "reward", "cashback", "refund", "registration fee", "security deposit",
    "guaranteed job", "work from home", "part time", "double your money",
    "crypto", "investment", "guaranteed return", "free gift", "selected",
    "tathkal", "turant", "band ho jayega", "inaam", "jeeta",
)

URGENCY_KEYWORDS = (
    "urgent", "immediately", "within 2 hours", "within 24 hours", "today only",
    "act now", "last chance", "expire", "expires", "suspended", "deactivated",
    "blocked", "final notice", "abhi", "turant", "jaldi", "aakhri mauka",
)

PAYMENT_KEYWORDS = (
    "upi", "paytm", "gpay", "phonepe", "pay", "payment", "transfer", "deposit",
    "fee", "fees", "charges", "processing fee", "bank account", "collect request",
    "qr code", "scan", "rs", "inr", "₹", "$", "send money", "bhejo", "bhugtan",
)

CREDENTIAL_KEYWORDS = (
    "otp", "pin", "upi pin", "password", "passcode", "cvv", "pan", "aadhaar",
    "aadhar", "atm", "debit card", "credit card", "bank details", "login",
    "verify account", "update kyc", "share code",
)


def normalize_text(text: str) -> str:
    """Normalize Unicode and tokenize URLs, emails, and phone numbers while preserving fraud signals."""
    if not isinstance(text, str):
        text = "" if text is None else str(text)
    normalized = unicodedata.normalize("NFKC", text)
    normalized = URL_REGEX.sub(" __URL__ ", normalized)
    normalized = EMAIL_REGEX.sub(" __EMAIL__ ", normalized)
    normalized = PHONE_REGEX.sub(
        lambda m: " __PHONE__ " if sum(ch.isdigit() for ch in m.group(0)) >= 8 else m.group(0),
        normalized,
    )
    normalized = re.sub(r"\s+", " ", normalized).strip().lower()
    return normalized


def normalize_corpus(texts: Iterable[str]) -> List[str]:
    return [normalize_text(t) for t in texts]


class TextNormalizer(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return normalize_corpus(X)


class CyberSignalExtractor(BaseEstimator, TransformerMixin):
    """Extract numeric cybersecurity indicators from raw text prior to normalization."""

    FEATURE_NAMES = [
        "url_count",
        "suspicious_keyword_count",
        "urgency_count",
        "payment_indicator_count",
        "credential_request_count",
        "text_length",
        "uppercase_ratio",
        "digit_ratio",
        "currency_symbol_count",
    ]

    def fit(self, X, y=None):
        return self

    def transform(self, X) -> csr_matrix:
        rows = []
        for raw in X:
            text = "" if raw is None else str(raw)
            lowered = unicodedata.normalize("NFKC", text).lower()
            length = max(len(text), 1)
            upper_count = sum(1 for ch in text if ch.isupper())
            digit_count = sum(1 for ch in text if ch.isdigit())

            url_count = len(URL_REGEX.findall(text))
            susp_count = sum(1 for kw in SUSPICIOUS_KEYWORDS if kw in lowered)
            urg_count = sum(1 for kw in URGENCY_KEYWORDS if kw in lowered)
            pay_count = sum(1 for kw in PAYMENT_KEYWORDS if kw in lowered)
            cred_count = sum(1 for kw in CREDENTIAL_KEYWORDS if kw in lowered)
            curr_count = len(CURRENCY_REGEX.findall(text))

            rows.append([
                float(url_count),
                float(susp_count),
                float(urg_count),
                float(pay_count),
                float(cred_count),
                float(min(len(text), 5000)) / 500.0,
                float(upper_count) / float(length),
                float(digit_count) / float(length),
                float(curr_count),
            ])
        return csr_matrix(np.asarray(rows, dtype=np.float64))


def build_feature_union() -> FeatureUnion:
    word_pipe = Pipeline([
        ("norm", TextNormalizer()),
        (
            "tfidf",
            TfidfVectorizer(
                ngram_range=(1, 2),
                min_df=2,
                max_features=12000,
                sublinear_tf=True,
                token_pattern=r"(?u)\b\w+\b|[₹$€£]",
            ),
        ),
    ])
    char_pipe = Pipeline([
        ("norm", TextNormalizer()),
        (
            "tfidf",
            TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(3, 5),
                min_df=3,
                max_features=15000,
                sublinear_tf=True,
            ),
        ),
    ])
    signal_pipe = Pipeline([
        ("extract", CyberSignalExtractor()),
        ("scale", MaxAbsScaler()),
    ])
    return FeatureUnion([
        ("word_tfidf", word_pipe),
        ("char_tfidf", char_pipe),
        ("cyber_signals", signal_pipe),
    ])
