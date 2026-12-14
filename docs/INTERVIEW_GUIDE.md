# FraudLens AI — Engineering & Interview Guide

## 1. Why FraudLens AI Was Developed
Modern scams span multiple channels—SMS, email, short URLs, fake job postings, UPI QR codes, and cropped screenshots—and attackers mix English, Hindi, and Hinglish urgency lures. A single regex or raw LLM wrapper is either brittle or opaque. FraudLens AI combines deterministic cybersecurity rules, an evaluated scikit-learn classifier, safe lexical/reputation URL inspection, OCR/QR extraction, and optional Gemini contextual reasoning into one auditable platform.

## 2. How the ML Model Works & Why TF-IDF + Logistic Regression
- **Why TF-IDF (Word + Character n-grams):** Fraud messages contain distinctive token n-grams (`registration fee`, `upi pin`) as well as obfuscated spellings (`k.y.c`, `ver1fy`) that character `3–5`-grams capture robustly at millisecond latency without GPU overhead.
- **Why Logistic Regression:** Among Logistic Regression, Multinomial Naive Bayes, and Random Forest evaluated via 5-fold CV and validation split, Logistic Regression achieved the highest 5-fold CV F1 (`0.9469`), validation F1 (`0.9588`), and validation ROC-AUC (`0.9976`), while naturally learning negative weights for benign banking safety notices (`"never share OTP"`), yielding `0` false positives on `678` real UCI test ham messages.

## 3. How Gemini Complements Traditional ML
Traditional TF-IDF struggles with subtle semantic pretexts, unseen multilingual phrasing, or explaining *why* a message manipulates a victim. With explicit user consent and PII redaction, Gemini provides structured JSON social-engineering explanations and multilingual guidance, while strict Pydantic validation and timeouts guarantee clean fallback to local ML + rules if unavailable.

## 4. How the Hybrid Risk Engine Works
Initial heuristic weights (`ML 40%`, `Rules 25%`, `Gemini 25%`, `URL 10%`) are dynamically normalized across *applicable and available* components. Crucially:
- Missing components are **excluded**, never scored as `0` (so missing evidence never lowers risk).
- Red flags are deduplicated across engines to prevent double-counting.
- Critical indicators (e.g., UPI PIN or advance-fee demands) trigger minimum High Risk escalation (`>= 65`).
- When insufficient readable input exists (e.g., blank OCR or undecoded QR), the engine returns `insufficient_evidence`.

## 5. Authentication & False Positive Handling
- **Auth Security:** Argon2id password hashing, 15-minute access JWTs stored only in React memory, rotating `HttpOnly` refresh cookies with reuse detection, and `X-CSRF-Token` checks.
- **False Positives:** Handled via balanced class weights, rule specificity, user feedback logging (`POST /scans/{id}/feedback`, intentionally decoupled from automatic production retraining), and clear disclaimers that scores are heuristic decision-support—not guarantees.

## 6. Trade-offs & Scalability Improvements
- **Current Trade-offs:** In-memory sliding-window rate limiter works per-process; SQLite is used only in isolated unit tests while PostgreSQL + `JSONB` powers production.
- **Next Scalability Steps:** Move rate limiting & URL reputation cache to Redis, offload batch OCR/PDF jobs to Celery/ARQ workers, calibrate ML probabilities with Platt scaling on larger domain-specific datasets, and store anonymized telemetry for offline human-in-the-loop retraining.
