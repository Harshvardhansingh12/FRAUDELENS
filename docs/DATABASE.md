# FraudLens AI — Database Schema

Managed via SQLAlchemy 2.0 (`backend/app/models/models.py`) and Alembic (`backend/alembic/versions/`).

```mermaid
erDiagram
    USERS ||--o{ SCANS : owns
    USERS ||--o{ FEEDBACK : submits
    USERS ||--|| USER_PREFERENCES : configures
    USERS ||--o{ REFRESH_SESSIONS : holds
    SCANS ||--o{ FEEDBACK : receives

    USERS {
        uuid id PK
        string name
        string email UK
        string password_hash
        string role
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    SCANS {
        uuid id PK
        uuid user_id FK
        string scan_type
        text sanitized_input
        int risk_score
        string risk_level
        string scam_category
        float ml_score
        float rule_score
        float ai_score
        float url_score
        text explanation
        jsonb red_flags
        jsonb recommendations
        jsonb analysis_metadata
        string model_version
        timestamptz created_at
    }

    USER_PREFERENCES {
        uuid id PK
        uuid user_id FK
        string theme
        string language
        boolean save_scan_history
        boolean allow_external_ai
        int retention_days
        timestamptz created_at
        timestamptz updated_at
    }

    FEEDBACK {
        uuid id PK
        uuid user_id FK
        uuid scan_id FK
        string reported_label
        text comments
        timestamptz created_at
    }

    REFRESH_SESSIONS {
        uuid id PK
        uuid user_id FK
        string token_hash UK
        timestamptz expires_at
        timestamptz revoked_at
        timestamptz created_at
    }

    URL_REPUTATION_CACHE {
        uuid id PK
        string url_hash UK
        jsonb reputation_result
        timestamptz checked_at
        timestamptz expires_at
    }
```

## Privacy & Retention Rules
- `user_preferences.save_scan_history` defaults to `false` (opt-in history).
- `scans.sanitized_input` stores only PII-redacted previews (`sanitize_preview` / `sanitize_url_for_storage`).
- Uploaded screenshots and QR images are processed in memory and never persisted to disk or database.
- `CASCADE` foreign-key deletions ensure `DELETE /api/v1/auth/account` removes all user data cleanly.
