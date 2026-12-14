# FraudLens AI — Intelligent Multimodal Scam Detection Platform

**Detect. Understand. Stay Protected.**

FraudLens AI is a full-stack cybersecurity web application that helps users inspect suspicious SMS messages, phishing emails, deceptive URLs, fake job offers, UPI payment requests, QR codes, and uploaded screenshots through an explainable **Hybrid Risk Scoring Engine** combining:

1. **Trained Machine Learning** (Scikit-learn TF-IDF word/character n-grams + engineered cybersecurity signals + Logistic Regression)
2. **Deterministic Cybersecurity Rule Engine** (advance-fee, fake KYC, OTP/UPI PIN traps, email spoofing, URL lexical analysis)
3. **URL Reputation Intelligence** (optional VirusTotal API v3 with SHA-256 DB cache & strict private/token URL exclusion)
4. **Google Gemini Contextual Reasoning** (optional, consent-gated, PII-redacted structured JSON explanations)

---

## Problem Statement & Solution

Digital fraud increasingly spans multiple modalities—SMS phishing, WhatsApp job offers, UPI collect traps, QR payloads, and screenshots—and often mixes English, Hindi, and Hinglish urgency lures. FraudLens AI unifies these channels into one privacy-first inspection workflow that **never opens suspicious URLs**, **never stores uploaded screenshots**, **transparently discloses missing evidence**, and **works offline locally** even when external APIs are unconfigured.

## Key Features

- **7 Detection Modules:** Text & SMS, Email Phishing, Website URL, Job Offer, Screenshot OCR (Tesseract + OpenCV), UPI & Payment Requests, and QR Code Inspector.
- **Hybrid Risk Engine:** Configurable initial heuristic weights (`ML 40%`, `Rules 25%`, `Gemini 25%`, `URL 10%`) dynamically redistributed across available applicable components—missing signals are never treated as safety.
- **Security & Privacy First:** Argon2id password hashing, 15-minute memory-only JWTs, rotating HttpOnly refresh cookies with reuse detection, CSRF double-submit tokens, PII redaction, and opt-in scan history.
- **Dashboard & Reports:** Live database-backed analytics (Recharts), searchable/filterable scan history, CSV/JSON export, analyst feedback, and server-side PDF safety reports (ReportLab).
- **Cybersecurity Awareness Center:** Educational guides plus India's official reporting channels (`cybercrime.gov.in` and helpline `1930`).

---

## Technology Stack

- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, Radix UI primitives, Framer Motion, Lucide Icons, Recharts, React Router, TanStack Query, Axios, React Hook Form, Zod
- **Backend:** Python 3.11, FastAPI, Uvicorn, SQLAlchemy 2.0 (Async), Alembic, Pydantic v2, Argon2-cffi, PyJWT, ReportLab, Pytest
- **ML & Vision:** Pandas, NumPy, Scikit-learn, Joblib, Matplotlib, Pillow, OpenCV (`opencv-python-headless`), Tesseract OCR (`pytesseract`), `google-genai`
- **Infrastructure:** PostgreSQL 16, Docker & Docker Compose, GitHub Actions, Vercel (Frontend), Render (Backend), Supabase (PostgreSQL)

---

## System Architecture

```mermaid
flowchart LR
    SPA["React + Vite Frontend"] -->|JWT + HttpOnly Refresh Cookie| API["FastAPI API (/api/v1)"]
    API --> Rules["Cybersecurity Rule Engine"]
    API --> ML["Scikit-learn ML Service"]
    API --> Vision["Tesseract OCR & OpenCV QR"]
    API -->|Consent + PII Redacted| Gemini["Google Gemini SDK"]
    API -->|Consent + Public URL Only| VT["VirusTotal API v3 + DB Cache"]
    Rules --> Risk["Hybrid Risk Scoring Engine"]
    ML --> Risk
    Gemini --> Risk
    VT --> Risk
    Risk --> PDF["ReportLab PDF Report"]
    API -->|Opt-in History| PG["PostgreSQL + Alembic"]
```

## Database ER Diagram

```mermaid
erDiagram
    USERS ||--o{ SCANS : owns
    USERS ||--o{ FEEDBACK : submits
    USERS ||--|| USER_PREFERENCES : configures
    USERS ||--o{ REFRESH_SESSIONS : holds
    SCANS ||--o{ FEEDBACK : receives
```

Detailed table definitions are documented in [docs/DATABASE.md](./docs/DATABASE.md).

---

## Machine Learning Pipeline & Observed Metrics

**Evaluation caution:** The checked-in `ml/evaluation/metrics.json` reports 8 UCI test messages with a training-message cosine similarity of at least 0.80 under its audit vectorizer. The training split groups near duplicates using a separately fitted vectorizer, so this audit does not prove that the same pairs crossed the grouping threshold, but it does show residual similarity and the benchmark should not be considered leakage-free. The figures below were from an earlier evaluation and do not match the current artifact. The current artifact reports UCI test F1 0.9701 and ROC-AUC 0.9974 on 1,043 messages; the supplementary test contains only 12 examples. These results do not establish real-world fraud performance.

- **Datasets:** [UCI SMS Spam Collection](https://archive.ics.uci.edu/ml/machine-learning-databases/00228/smsspamcollection.zip) (CC BY 4.0) paired with a separately tagged `supplementary_curated` multi-domain corpus (`ml/datasets/PROVENANCE.md`), deduplicated by normalized SHA-256 hash prior to stratified splitting (`5,207` unique records).
- **Model Selection (by 5-fold CV & Validation F1, never test-set optimization):**
  - **Logistic Regression (Selected):** CV F1 `0.9469` | Val F1 `0.9588` | Val ROC-AUC `0.9976`
  - Multinomial Naive Bayes: CV F1 `0.9398` | Val F1 `0.9543` | Val ROC-AUC `0.9924`
  - Random Forest: CV F1 `0.9090` | Val F1 `0.9198` | Val ROC-AUC `0.9959`
- **UCI Held-Out Test Split (`n=774`, real public SMS):**
  - Accuracy: `0.9961` | Precision: `1.0000` | Recall: `0.9688` | F1-Score: `0.9841` | ROC-AUC: `1.0000`
  - False Positive Rate: `0.0000` (`0/678`) | False Negative Rate: `0.0312` (`3/96`)

Reproduce training & evaluation:
```powershell
backend\.venv\Scripts\python.exe ml\datasets\prepare_datasets.py
backend\.venv\Scripts\python.exe ml\train.py
backend\.venv\Scripts\python.exe ml\evaluate.py
```

---

## Local Setup

### Option 1: Docker Compose (Recommended)
```bash
docker compose up --build
```
Frontend: `http://localhost:5173` • Backend Swagger: `http://localhost:8000/docs`

### Option 2: Windows PowerShell (Manual Without Docker)
1. **Backend:**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r requirements.txt
   copy .env.example .env
   # Set DATABASE_URL in .env (PostgreSQL or sqlite+aiosqlite:///./fraudlens_local.db for quick local test)
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
2. **Frontend:**
   ```powershell
   cd frontend
   npm install
   copy .env.example .env
   npm run dev
   ```

---

## Environment Variables

See [`backend/.env.example`](./backend/.env.example) and [`frontend/.env.example`](./frontend/.env.example).
- **Required in Production:** `DATABASE_URL`, `JWT_SECRET_KEY` (>= 32 chars), `CORS_ORIGINS`, `VITE_API_BASE_URL`
- **Optional (Degraded Local Mode if unset):** `GEMINI_API_KEY`, `GEMINI_MODEL`, `VIRUSTOTAL_API_KEY`, `TESSERACT_CMD`

---

## Testing

```powershell
# Backend Pytest suite
cd backend; .\.venv\Scripts\pytest.exe -v

# Frontend Vitest + React Testing Library
cd frontend; npm test

# End-to-End Playwright tests (against running backend + frontend)
cd frontend; npx playwright test
```

---

## Application Screenshots

| Landing Page | Dashboard |
|---|---|
| ![Landing](./docs/screenshots/01-landing.png) | ![Dashboard](./docs/screenshots/02-dashboard.png) |

| Universal Scam Scanner | Analysis Report |
|---|---|
| ![Scanner](./docs/screenshots/03-scanner.png) | ![Analysis Report](./docs/screenshots/04-analysis-result.png) |

---

## Documentation Index

- [Architecture Guide](./docs/ARCHITECTURE.md)
- [API Reference](./docs/API.md)
- [Database Schema](./docs/DATABASE.md)
- [ML Pipeline & Evaluation](./docs/ML_PIPELINE.md) & [Model Card](./ml/MODEL_CARD.md)
- [Security Controls](./docs/SECURITY.md)
- [Deployment Guide (Vercel, Render, Supabase)](./docs/DEPLOYMENT.md)
- [Engineering & Interview Guide](./docs/INTERVIEW_GUIDE.md)

## Known Limitations
- Scores represent heuristic/statistical signal fusion—not calibrated fraud probabilities or guarantees of safety.
- Multilingual ML coverage on Hindi/Hinglish has small test sample size and benefits from Gemini contextual reasoning when enabled.
- FraudLens AI does not automatically submit reports to authorities; report Indian cybercrime via `cybercrime.gov.in` or `1930`.

## License
MIT License — see [LICENSE](./LICENSE).
