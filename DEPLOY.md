# Deployment Guide

## Stack
- Backend: FastAPI + Gunicorn/Uvicorn
- Frontend: Vite React static build
- DB: MySQL (recommended: managed service)

## Option A: Render (Backend + Frontend)

### 1. Push repository to GitHub
- Ensure latest code is committed.

### 2. Create services with `render.yaml`
- In Render dashboard, choose **New > Blueprint**.
- Select your repo.
- Render reads `render.yaml` and creates:
  - `ai-trading-backend` (web service)
  - `ai-trading-frontend` (static site)

### 3. Set required backend env vars
- `DATABASE_URL` (MySQL URI)
- `SECRET_KEY`
- `ENCRYPTION_KEY` (Fernet key)
- `FRONTEND_URL` (frontend public URL)
- `UPSTOX_CLIENT_ID`
- `UPSTOX_CLIENT_SECRET`
- `UPSTOX_REDIRECT_URI` (must match Upstox app config)
- `NEWS_API_KEY` (optional but recommended)

### 4. Set required frontend env vars
- `VITE_API_URL` = backend public URL, e.g. `https://ai-trading-backend.onrender.com`
- `VITE_WS_URL` = backend WS base URL, e.g. `wss://ai-trading-backend.onrender.com`

### 5. Redeploy both services
- Deploy backend first, then frontend.

## Option B: Backend on Render + Frontend on Vercel

### Backend
- Create a Python web service using:
  - Root directory: `backend`
  - Build command: `pip install --upgrade pip && pip install -r requirements.txt`
  - Start command: `gunicorn -k uvicorn.workers.UvicornWorker -w 2 -b 0.0.0.0:$PORT main:app`
- Set the same backend env vars listed above.

### Frontend
- Import `frontend` project in Vercel.
- Ensure `frontend/vercel.json` exists (already included) for SPA routing.
- Set:
  - `VITE_API_URL`
  - `VITE_WS_URL`

## Database Notes
- Use managed MySQL (Render, AWS RDS, PlanetScale, etc.).
- Make sure backend can reach DB network.
- Use a least-privileged DB user (not root).

## Production Checklist
- Rotate all secrets before production.
- Set strong `SECRET_KEY`.
- Ensure Upstox redirect URI matches deployed backend callback.
- Set `FRONTEND_URL` to exact deployed frontend origin.
- Keep `PAPER_TRADING=true` until you explicitly verify live order flow.

## Verify After Deploy
- `GET /` returns health payload.
- Register/login works.
- `/market/snapshot` works.
- `/predict/{symbol}` works for symbols in your universe.
- WebSocket `/ws/prices/{symbol}` connects from frontend.
