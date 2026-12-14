# FraudLens AI — Deployment Guide

## 1. Local Docker Compose
```bash
docker compose up --build
```
Services started:
- PostgreSQL 16 (`localhost:5432`) with persistent `fraudlens_pgdata` volume and healthcheck
- FastAPI Backend (`localhost:8000`) running `alembic upgrade head` automatically before Uvicorn
- Nginx-served React Frontend (`localhost:5173`)

## 2. Database (Supabase PostgreSQL)
1. Create a Supabase project and copy the **Session Pooler** or direct PostgreSQL connection string.
2. Format `DATABASE_URL` for async SQLAlchemy:
   `postgresql+asyncpg://postgres.<project>:<password>@<host>:5432/postgres?ssl=require`
3. Run migrations from `backend/`:
   ```bash
   alembic upgrade head
   ```

## 3. Backend (Render)
1. Deploy using the root [render.yaml](../render.yaml) Docker blueprint (context `.`, Dockerfile `backend/Dockerfile`), which bundles Tesseract OCR, Python 3.11 dependencies, and the trained `ml/models/scam_classifier.joblib` artifact.
2. Configure secrets in Render Dashboard:
   - `APP_ENV=production`
   - `DATABASE_URL` (Supabase PostgreSQL URL)
   - `JWT_SECRET_KEY` (>= 32 random chars)
   - `CORS_ORIGINS` (your Vercel frontend origin, e.g. `https://fraudlens-ai.vercel.app`)
   - Optional: `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-2.5-flash`, `VIRUSTOTAL_API_KEY`
3. Health Check Path: `/api/v1/health`.

## 4. Frontend (Vercel)
1. Import repository in Vercel with Root Directory set to `frontend`.
2. Framework Preset: `Vite` (Build Command: `npm run build`, Output Directory: `dist`).
3. [frontend/vercel.json](../frontend/vercel.json) configures SPA route rewrites and security headers.
4. Set environment variable `VITE_API_BASE_URL=https://<your-render-backend>/api/v1`.
