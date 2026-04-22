# Setup Guide

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.11+ | Django backend |
| Node.js | 18+ | React frontend |
| Docker | 24+ | Optional — containerised stack |
| gcloud CLI | latest | Optional — GCP deployment |

---

## Option A — Manual (recommended for development)

### 1. Backend

```bash
cd backend

# Create and activate virtual environment
python3.11 -m venv venv3-11
source venv3-11/bin/activate          # Windows: venv3-11\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — defaults work for local dev (USE_GCP=False, SQLite)

# Initialise database
python manage.py migrate

# (Optional) create admin user and seed sample data
python manage.py createsuperuser
python manage.py init_sample_data

# Start server
python manage.py runserver 0.0.0.0:8000
```

Backend is available at:
- API root: **http://localhost:8000/api/**
- Admin: **http://localhost:8000/admin/**

### 2. Frontend

```bash
cd ui

# Install dependencies
npm install

# Configure environment (defaults work out of the box)
cp .env.example .env.local
# VITE_API_BASE_URL=http://localhost:8000/api  ← default

# Start dev server
npm run dev
```

Frontend is available at **http://localhost:3000** — all `/api` requests are proxied to Django via Vite's proxy config.

---

## Option B — Docker Compose (full stack, dev)

```bash
# From repo root
cp .env.example .env
# Edit .env if needed (NGROK_AUTHTOKEN required only for Cloud Tasks testing)

docker compose -f docker-compose.full.yml up
```

| Service | URL |
|---------|-----|
| React UI | http://localhost:3000 |
| Django API | http://localhost:8000/api |
| Django Admin | http://localhost:8000/admin |

To tear down (keep volumes):
```bash
docker compose -f docker-compose.full.yml down
```

To tear down completely (remove images + volumes):
```bash
docker compose -f docker-compose.full.yml down --rmi all -v --remove-orphans
```

---

## Option C — Docker Compose (production-like)

Uses PostgreSQL, CloudBeaver DB viewer, and optionally ngrok for Cloud Tasks.

```bash
cp .env.prod.example .env.prod
# Fill in: NGROK_AUTHTOKEN, DJANGO_SECRET_KEY, POSTGRES_PASSWORD, CB_ADMIN_PASSWORD

docker compose -f docker-compose.prod.yml --env-file .env.prod up -d

# Follow logs
docker compose -f docker-compose.prod.yml --env-file .env.prod logs -f

# Get ngrok public URL (needed for TASK_HANDLER_URL)
./get_ngrok_url.sh
```

| Service | URL |
|---------|-----|
| React UI | http://localhost:3000 |
| Django API | http://localhost:8000/api |
| CloudBeaver | http://localhost:8978 |

**CloudBeaver first login:**  
User: `cbadmin` / Password: `<CB_ADMIN_PASSWORD from .env.prod>`  
Connection is pre-configured — click the "PostgreSQL (cross_platform)" entry and connect.

> **Inside Docker network:** services connect via Docker service names, not `localhost`.  
> CloudBeaver → PostgreSQL: host = `postgres`, port = `5432`  
> From your host machine: `localhost:5433`

To tear down (complete):
```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod down --rmi all -v --remove-orphans
```

---

## Testing Cloud Tasks Locally (ngrok)

Cloud Tasks requires a **publicly reachable** webhook URL. Use ngrok to expose your local server:

```bash
# Start ngrok (separate terminal)
docker run -it -p 4040:4040 --network="host" \
  -e NGROK_AUTHTOKEN=<your-token> \
  ngrok/ngrok:latest http localhost:8000

# Get the forwarding URL
./get_ngrok_url.sh
# → e.g. https://abc123.ngrok-free.app
```

Set `TASK_HANDLER_URL` in your `.env`:
```
TASK_HANDLER_URL=https://abc123.ngrok-free.app/api/process/process_upload/
```

Then restart the Django server.

---

## Environment Variables — `backend/.env`

| Variable | Default | Description |
|----------|---------|-------------|
| `DEBUG` | `True` | Set `False` in production |
| `DJANGO_SECRET_KEY` | dev value | Change in production |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,0.0.0.0` | Add your domain in prod |
| `USE_CLOUD_SQL` | `False` | `True` → use PostgreSQL |
| `DB_HOST` / `DB_PORT` / `DB_USER` / `DB_PASSWORD` / `DB_NAME` | — | Required when `USE_CLOUD_SQL=True` |
| `USE_GCP` | `False` | `True` → call real GCP APIs |
| `GCP_PROJECT_IDS` | `primary-test-project,...` | Comma-separated list |
| `GCP_PRIMARY_PROJECT` | `primary-test-project` | Project hosting Cloud Tasks queue |
| `CLOUD_TASKS_QUEUE` | `default` | GCP queue name |
| `CLOUD_TASKS_LOCATION` | `us-central1` | Queue region |
| `TASK_HANDLER_URL` | `http://localhost:8000/api/process/process_upload/` | Callback URL — use ngrok locally |
| `GOOGLE_APPLICATION_CREDENTIALS` | — | Path to service account JSON (or use ADC) |

---

## First-Run Verification

```bash
# Backend health
curl http://localhost:8000/api/projects/
# → []  (empty list, 200 OK)

# Frontend
open http://localhost:3000

# Admin panel
open http://localhost:8000/admin
```

---

## npm Scripts (ui/)

```bash
npm run dev          # Dev server with HMR
npm run build        # Production bundle → dist/
npm run preview      # Serve production build locally
npm run type-check   # TypeScript type check only
```
