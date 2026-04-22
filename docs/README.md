# Tabular Storage — Documentation Index

A full-stack application for managing multi-project GCP data ingestion pipelines.  
**Stack:** Django REST API · React/TypeScript UI · BigQuery · Cloud Storage · Cloud Tasks

---

## Docs at a Glance

| File | What it covers |
|------|---------------|
| [ARCHITECTURE.md](./ARCHITECTURE.md) | System design, data models, upload pipeline, resource naming |
| [SETUP.md](./SETUP.md) | Local development (manual & Docker), first-run checklist |
| [API.md](./API.md) | All REST endpoints with request/response examples |
| [CONFIGURATION.md](./CONFIGURATION.md) | Env vars, schema examples, Docker Compose variations |
| [DEPLOYMENT.md](./DEPLOYMENT.md) | GCP service account setup, Cloud Run, cross-project access |
| [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) | Common errors and fixes |

---

## Project Layout

```
tabular-storage/
├── backend/               # Django backend (Python 3.11)
│   ├── core/                 # Main Django app
│   │   ├── models.py         # 5 data models
│   │   ├── views.py          # 5 ViewSets / 25+ endpoints
│   │   ├── gcp_manager.py    # BigQuery, GCS, Cloud Tasks clients
│   │   ├── csv_validator.py  # Pre-upload schema validation
│   │   ├── deletion_service.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── migrations/
│   ├── data_storage_app/     # Django project settings
│   ├── requirements.txt
│   ├── Dockerfile / Dockerfile.dev
│   ├── manage.py
│   └── run_server.sh
│
├── ui/                       # React frontend (TypeScript / Vite)
│   ├── src/
│   │   ├── pages/            # ProjectsPage, AccountDetailPage,
│   │   │                     # DataSourceDetailPage, FileUploadPage
│   │   ├── components/ui/    # Shared UI components
│   │   ├── lib/              # Axios API client
│   │   ├── store/            # Zustand global state
│   │   └── App.tsx           # Router
│   ├── Dockerfile / Dockerfile.dev
│   └── vite.config.ts
│
├── cloudbeaver-config/       # CloudBeaver DB viewer (prod only)
├── docs/                     # ← You are here
├── test_files/               # Sample CSV files for testing
├── docker-compose.full.yml   # Dev full-stack compose
├── docker-compose.prod.yml   # Production compose (+ Postgres + CloudBeaver)
├── .env.example              # Root env template (ngrok, GCP project IDs)
└── start_servers.sh          # Convenience start script
```

---

## Quick Start (TL;DR)

```bash
# Backend
cd backend
cp .env.example .env
python -m venv venv3-11 && source venv3-11/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000

# Frontend (new terminal)
cd ui
npm install
npm run dev
```

Open **http://localhost:3000** — the UI proxies all `/api` calls to the Django backend.

See [SETUP.md](./SETUP.md) for full instructions including Docker options.
