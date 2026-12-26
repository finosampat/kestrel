# KESTREL — Deployment Guide

KESTREL follows the same deployment topology as `finosampat/edgefinder-ai`:

- **Backend API + PostgreSQL 16 + Redis 7:** Deployed on **Render** using `render.yaml`.
- **Frontend SPA (`kestrel.patbots.com`):** Deployed on **Vercel** using `web/vercel.json`.
- **DNS (`kestrel.patbots.com`):** Managed at **GoDaddy** (CNAME `kestrel` -> Vercel target).

## 1. Local Development (Docker Compose)

```bash
cp .env.example .env
docker compose up --build
```

Services started:
- Frontend (`web`): `http://localhost:5173`
- Backend API (`api`): `http://localhost:8000` (Swagger docs at `/docs`)
- PostgreSQL 16 (`postgres`): `localhost:5432`
- Redis 7 (`redis`): `localhost:6379`
- Background Worker (`worker`)
- Periodic Scheduler (`scheduler`)

## 2. Local Development (Without Docker)

### Backend
```bash
cd api
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd web
npm install
npm run dev
```

## 3. Production Deployment (Render + Vercel)

1. **Render:** Connect `finosampat/kestrel` as a Render Blueprint; `render.yaml` provisions `kestrel-api`, `kestrel-db` (PostgreSQL 16), and `kestrel-redis` (Redis 7).
2. **Vercel:** Import `finosampat/kestrel` with Root Directory `web/`, set `VITE_API_URL=https://<render-service>.onrender.com/api/v1`, and attach custom domain `kestrel.patbots.com`.
3. **GoDaddy DNS:** Add CNAME `kestrel` pointing to Vercel's assigned CNAME target.
4. **Live Market Data (Optional):** Set `MARKET_DATA_PROVIDER=alpaca` (with `ALPACA_API_KEY`, `ALPACA_API_SECRET`) or `polygon` (with `POLYGON_API_KEY`). Leave `MARKET_DATA_PROVIDER=simulated` for deterministic demo mode.
