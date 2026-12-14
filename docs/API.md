# FraudLens AI — REST API Reference (`/api/v1`)

Interactive OpenAPI/Swagger documentation is available at `/docs` and ReDoc at `/redoc` when the backend is running.

## Authentication (`/api/v1/auth`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/auth/register` | Public | Register user, create default preferences, issue JWT access token & rotating HttpOnly refresh/CSRF cookies. |
| `POST` | `/auth/login` | Public | Verify Argon2 password hash, issue access token & cookies. |
| `POST` | `/auth/refresh` | Cookie + `X-CSRF-Token` | Rotate refresh session (with reuse detection) and issue new access token. |
| `POST` | `/auth/logout` | Cookie + `X-CSRF-Token` | Revoke active refresh session and clear auth cookies. |
| `GET` | `/auth/me` | Bearer JWT | Fetch current user profile and preferences. |
| `PATCH` | `/auth/me` | Bearer JWT | Update user profile name. |
| `PATCH` | `/auth/preferences` | Bearer JWT | Update theme, language, `save_scan_history`, `allow_external_ai`, `retention_days`. |
| `DELETE` | `/auth/account` | Bearer JWT | Permanently delete user account and cascaded records. |

## Analysis Modules (`/api/v1/scan`)
All scan endpoints require a valid Bearer JWT and honor `save_history`, `use_external_ai`, and `language` overrides.
- `POST /scan/text` — JSON `{ text, save_history?, use_external_ai?, language? }`
- `POST /scan/email` — JSON `{ subject, sender, reply_to?, body, headers?, ... }`
- `POST /scan/url` — JSON `{ url, ... }`
- `POST /scan/job` — JSON `{ title?, company?, salary_offered?, contact_channel?, description, ... }`
- `POST /scan/payment` — JSON `{ message, upi_id?, amount?, request_type?, ... }`
- `POST /scan/screenshot` — `multipart/form-data` (`file` PNG/JPEG/WEBP <= 5 MB or `edited_text`)
- `POST /scan/qr` — `multipart/form-data` (`file` PNG/JPEG/WEBP <= 5 MB)

## Scan Management & Reports (`/api/v1/scans`)
- `GET /scans?page=1&page_size=10&search=&category=&risk_level=&date_from=&date_to=` — Paginated user-scoped history.
- `GET /scans/export?format=json|csv` — Export user's saved scans.
- `GET /scans/{scan_id}` — Fetch single saved scan (404 if not owned by caller).
- `DELETE /scans/{scan_id}` — Delete single scan.
- `DELETE /scans` — Clear all saved scans for caller.
- `GET /scans/{scan_id}/report` — Download server-generated PDF report (`application/pdf`).
- `POST /scans/{scan_id}/feedback` — Submit analyst feedback (`confirmed_scam`, `false_positive`, `false_negative`, `uncertain`).

## Dashboard & System
- `GET /dashboard/stats` — Real DB totals and 5 most recent scans.
- `GET /dashboard/trends?days=14` — Daily trend counts.
- `GET /dashboard/categories` — Category distribution counts.
- `GET /health` — Liveness probe.
- `GET /ready` — Readiness probe (DB connectivity, ML loaded, Gemini/VirusTotal configuration status).
- `GET /model/info` — Loaded ML artifact version, estimator type, and known limitations.
