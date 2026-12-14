# FraudLens AI — Security Architecture & Threat Controls

## Authentication & Session Security
- **Password Storage:** Argon2id hashing via `argon2-cffi`.
- **Short-Lived Access Tokens:** HS256 JWTs (`ACCESS_TOKEN_EXPIRE_MINUTES=15`) kept in frontend memory (never `localStorage`) to eliminate persistent XSS token theft.
- **Rotating Refresh Tokens:** Opaque 48-byte tokens stored SHA-256 hashed in `refresh_sessions`, delivered in `HttpOnly`, `SameSite` cookies. Replaying a rotated refresh token triggers automatic revocation of all active sessions for that user.
- **CSRF Protection:** Cookie-authenticated endpoints (`/auth/refresh`, `/auth/logout`) enforce double-submit `X-CSRF-Token` verification against `fraudlens_csrf`.

## Input, Upload & Network Boundaries
- **SSRF Prevention:** FraudLens never opens or fetches user-supplied URLs. URL analysis is purely lexical (`url_service.py`), plus optional VirusTotal API v3 lookup through a fixed trusted endpoint.
- **Private & Sensitive URL Filtering:** Loopback/private/link-local IPs and URLs containing `token=`, `password=`, `otp=`, `code=`, or userinfo `@` are blocked from external VirusTotal submission.
- **Upload Hardening:** Screenshot and QR endpoints verify image magic bytes via Pillow (`PNG`, `JPEG`, `WEBP` only), enforce <= 5 MB size and <= 4096x4096 dimension bounds, process strictly in memory, and never retain uploaded images.
- **Prompt Injection Defense:** User content sent to Gemini is PII-redacted and enclosed inside `<UNTRUSTED_CONTENT>` tags with explicit system instructions treating it strictly as passive data; outputs are validated against a strict Pydantic JSON schema.
- **XSS & Headers:** React escapes all text nodes; highlighted phrases render via JSX `<mark>` spans (no `dangerouslySetInnerHTML`). FastAPI adds `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Content-Security-Policy`.
