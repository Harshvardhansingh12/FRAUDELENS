# FraudLens AI — System Architecture

## Overview
FraudLens AI follows a layered, defense-in-depth architecture separating the React SPA, FastAPI REST gateway, synchronous/threaded ML & computer-vision workers, external intelligence connectors, and relational persistence.

```mermaid
flowchart LR
    User["User Browser (React + Vite SPA)"] -->|HTTPS / Bearer JWT + HttpOnly Refresh Cookie| API["FastAPI REST API (/api/v1)"]
    API --> Auth["Auth & Security Layer (Argon2, JWT, CSRF, Rate Limiter)"]
    API --> Pipeline["Scan Orchestrator (scan_service.py)"]

    Pipeline --> Rules["Cybersecurity Rule Engine (SMS, Email, Job, UPI, URL Lexical)"]
    Pipeline --> ML["ML Inference Service (TF-IDF + Logistic Regression)"]
    Pipeline --> Media["Media Processors (Tesseract OCR & OpenCV QR)"]
    Pipeline -->|Consent + PII Redacted| Gemini["Google Gemini SDK (Contextual JSON)"]
    Pipeline -->|Consent + Public URL Only| VT["VirusTotal API v3 + DB Cache"]

    Rules --> Risk["Hybrid Risk Scoring Engine (40/25/25/10 Dynamic Weights)"]
    ML --> Risk
    Gemini --> Risk
    VT --> Risk

    Risk --> PDF["ReportLab PDF Generator"]
    Pipeline -->|Opt-in Save History| DB["PostgreSQL (SQLAlchemy + Alembic)"]
```

## Non-Blocking Execution
CPU-bound tasks (scikit-learn inference, OpenCV image preprocessing, Tesseract OCR, QR decoding, and ReportLab PDF generation) are dispatched via `asyncio.to_thread` so FastAPI's async event loop remains responsive under concurrent requests.

## Graceful Degraded Mode
- If `GEMINI_API_KEY` is unset, rate-limited, or user consent is disabled, FraudLens runs locally using ML + rules + URL lexical checks and surfaces `degraded_modes` and `missing_components`.
- If `VIRUSTOTAL_API_KEY` is unset or a URL contains private IPs or sensitive tokens (`token=`, `password=`, etc.), external lookups are skipped and lexical scoring is preserved without treating missing data as safety.
