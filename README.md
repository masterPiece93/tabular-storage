# Tabular Storage

A full-stack application for managing multi-project GCP data ingestion pipelines.

**Data flows:** CSV / Excel → Cloud Storage → BigQuery (via Cloud Tasks)  
**Hierarchy:** GCP Project → Account (BQ dataset + GCS bucket) → DataSource (BQ table + schema) → File Uploads

---

## Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, Django 4.2, Django REST Framework |
| Frontend | React 18, TypeScript, Vite, TailwindCSS, Zustand |
| Database | SQLite (dev) / PostgreSQL 15 (prod) |
| GCP | BigQuery · Cloud Storage · Cloud Tasks |
| Infra | Docker Compose, Google Cloud Run |

---

## Quick Start

```bash
# Backend
cd backend
python3.11 -m venv venv3-11 && source venv3-11/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate && python manage.py runserver 0.0.0.0:8000

# Frontend (new terminal)
cd ui && npm install && npm run dev
```

Open **http://localhost:3000**

Or with Docker Compose:

```bash
cp .env.example .env
docker compose -f docker-compose.full.yml up
```

---

## Docker Compose Commands

```bash
# Dev full stack
docker compose -f docker-compose.full.yml up
docker compose -f docker-compose.full.yml down --rmi all -v --remove-orphans

# Production stack (Postgres + CloudBeaver + ngrok)
cp .env.prod.example .env.prod   # fill in secrets
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d
docker compose -f docker-compose.prod.yml --env-file .env.prod logs -f
docker compose -f docker-compose.prod.yml --env-file .env.prod down --rmi all -v --remove-orphans

# Get ngrok URL (for Cloud Tasks callback)
./get_ngrok_url.sh
```

---

## Documentation

| Doc | Purpose |
|-----|---------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design, data models, upload pipeline |
| [docs/SETUP.md](docs/SETUP.md) | Local dev setup (manual & Docker) |
| [docs/API.md](docs/API.md) | REST endpoints with examples |
| [docs/CONFIGURATION.md](docs/CONFIGURATION.md) | Env vars, schema format, GCP IAM script |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Cloud Run / App Engine deployment |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Common errors and fixes |

---

## TODO

### Infrastructure
- **P0** Set up own GCP billing account
- **P1** Full Docker Compose e2e (local Postgres + Cloud Run support)
- **P1** Seed data creates live GCS + BigQuery records
- **P2** Cloud Tasks in a separate container using Pub/Sub

### Functionality
- Edit operations (update project / account / datasource)
- Batch file upload
- User authentication
