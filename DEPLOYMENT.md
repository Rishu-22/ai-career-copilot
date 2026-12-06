# Production Deployment Guide (Netlify + Render + PostgreSQL)

## 1. Deploy Backend to Render (`backend/`)

1. Push this repository to GitHub.
2. In Render.com, choose **New -> Blueprint** and select `backend/render.yaml` (or create a **Web Service** with **Docker** runtime pointing to `backend/Dockerfile` and root directory `backend`).
3. Render automatically provisions the `ai-career-copilot-db` PostgreSQL database and injects `DATABASE_URL` and `JWT_SECRET`.
4. Set optional environment variables in Render Dashboard:
   - `FRONTEND_URL`: `https://<your-site>.netlify.app` (automatically added to CORS origins)
   - `GEMINI_API_KEY`: Your Gemini API key (optional; DemoProvider works without it)
5. On startup, the Docker container automatically runs `alembic upgrade head` against PostgreSQL and starts Uvicorn, verified by `/health`.

### PostgreSQL Migration Notes (SQLite -> PostgreSQL)
- SQLAlchemy models and Alembic migrations (`backend/alembic/`) are dual-compatible with SQLite and PostgreSQL.
- `postgres://` URLs (legacy Render/Heroku format) are automatically normalized to `postgresql://` in `app/core/config.py`.
- Do not copy `career_copilot.db` to production; let `alembic upgrade head` initialize a clean PostgreSQL schema.

## 2. Deploy Frontend to Netlify (`frontend/`)

1. In Netlify, choose **Add new site -> Import an existing project** and connect your GitHub repo.
2. Set **Base directory** to `frontend`.
   - Netlify reads `frontend/netlify.toml` (`npm run build`, publish `.next`, `@netlify/plugin-nextjs`).
3. Add Environment Variable in **Site configuration -> Environment variables**:
   - `NEXT_PUBLIC_API_URL` = `https://<your-render-service>.onrender.com/api/v1`
4. Trigger **Deploy site**.
5. Copy your live `https://<your-site>.netlify.app` URL back into Render's `FRONTEND_URL` environment variable so CORS allows browser requests.
