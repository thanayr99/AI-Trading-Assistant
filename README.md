# AI Trading Assistant

Full-stack starter for a trading assistant with:
- FastAPI + SQLAlchemy + MySQL backend
- JWT auth + Upstox OAuth endpoints
- ML prediction and backtest endpoints
- React + Vite + Tailwind frontend
- Live WebSocket price stream
- Admin analytics and sentiment/risk widgets

## Disclaimer
This platform provides AI-based predictions for educational purposes only. It does not guarantee profits. Users trade at their own risk.

## Backend Setup
1. Create Python 3.11+ environment.
2. Install dependencies:
   pip install -r backend/requirements.txt
3. Configure environment:
   copy backend/.env.example backend/.env
4. Set `ENCRYPTION_KEY` (Fernet key):
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
5. Start API (from `backend/` directory):
   uvicorn main:app --reload --host 0.0.0.0 --port 8000

## Frontend Setup
1. Install dependencies:
   cd frontend && npm install
2. Configure environment:
   copy .env.example .env
3. Run app:
   npm run dev

## Core API Endpoints
- Auth: `/auth/register`, `/auth/login`
- Upstox: `/upstox/login`, `/upstox/callback`, `/upstox/refresh`
- Trading: `/portfolio`, `/holdings`, `/place-order`, `/order-history`
- Prediction: `/predict/{symbol}`, `/prediction-history`, `/backtest/{symbol}`
- Sentiment: `/sentiment/{symbol}`
- Market seed: `/market/seed/{symbol}`
- Admin: `/admin/analytics`
- Live prices: `ws://localhost:8000/ws/prices/{symbol}`

## Project Structure
- `backend/` FastAPI services, routers, models, schemas, ML logic
- `frontend/` React pages, components, hooks, services

## Deployment Notes
- Backend: Gunicorn + Uvicorn workers on Render/AWS EC2.
- Frontend: Vercel.
- Database: MySQL on AWS RDS.
- Set CORS `FRONTEND_URL` and secure env vars in deployment platform.

For full production setup steps, see `DEPLOY.md`.
