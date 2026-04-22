# Backend Developer Reference — `backend/`

Django REST API backend for the Tabular Storage project.

> **Canonical docs** (architecture, API reference, deployment, configuration, troubleshooting) live in
> [`/docs/`](../../docs/README.md). This file covers backend-specific development topics only.

---

## Contents

1. [Project Layout](#1-project-layout)
2. [Running the Server](#2-running-the-server)
3. [Environment Variables](#3-environment-variables)
4. [Django Management Commands](#4-django-management-commands)
5. [Key Modules](#5-key-modules)
6. [Tests](#6-tests)
7. [Logging](#7-logging)
8. [Django Admin](#8-django-admin)

---

## 1. Project Layout

```
backend/
├── core/                          # Main Django application
│   ├── models.py                  # GCPProject, Account, DataSource,
│   │                              #   FileUpload, CloudTaskJob
│   ├── views.py                   # 5 ModelViewSets (25+ endpoints)
│   ├── serializers.py             # DRF serializers for all models
│   ├── urls.py                    # URL routing for core app
│   ├── admin.py                   # Django admin registrations
│   ├── apps.py
│   ├── gcp_manager.py             # BigQueryManager, CloudStorageManager,
│   │                              #   CloudTasksManager, inject_metadata_into_csv
│   ├── csv_validator.py           # CSVValidator — pre-upload schema validation
│   ├── deletion_service.py        # Atomic delete operations (DB + GCP)
│   ├── migrations/
│   │   ├── 0001_initial.py
│   │   └── 0002_fileupload_upload_id.py
│   ├── management/
│   │   └── commands/
│   │       ├── init_sample_data.py        # Seed DB with demo records
│   │       └── cleanup_bq_staging_tables.py
│   └── tests/                     # Test suite (see §6)
│       ├── __init__.py
│       ├── test_models.py
│       ├── test_csv_validator.py
│       └── test_file_upload_views.py
│
├── data_storage_app/              # Django project package
│   ├── settings.py                # All settings (reads from .env)
│   ├── urls.py                    # Root URL conf
│   ├── wsgi.py
│   └── asgi.py
│
├── logs/                          # Log output (git-ignored)
│   ├── django.log
│   └── gcp_operations.log
│
├── .env                           # Local config (copy from .env.example)
├── .env.example                   # Safe defaults for local dev
├── requirements.txt               # Python dependencies
├── manage.py
├── Dockerfile                     # Production image
├── Dockerfile.dev                 # Development image (hot-reload)
├── docker-compose.yml             # Backend-only dev compose
├── app.yaml                       # Google App Engine config
└── run_server.sh                  # Convenience start script
```

---

## 2. Running the Server

### Manual (recommended for development)

```bash
cd backend

# First time: create virtual environment
python3.11 -m venv venv3-11
source venv3-11/bin/activate

pip install --upgrade pip
pip install -r requirements.txt

# Configure — defaults work for local dev (SQLite, USE_GCP=False)
cp .env.example .env

# Initialise DB
python manage.py migrate

# Optional: seed demo data and create admin user
python manage.py init_sample_data
python manage.py createsuperuser

# Start
python manage.py runserver 0.0.0.0:8000
```

API root: **http://localhost:8000/api/**  
Admin: **http://localhost:8000/admin/**

### Via Docker

```bash
# Backend only (SQLite, no GCP)
docker compose -f backend/docker-compose.yml up

# Full stack including React UI
docker compose -f docker-compose.full.yml up          # from repo root

# Full production stack (Postgres + CloudBeaver + ngrok)
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d
```

---

## 3. Environment Variables

Copy `backend/.env.example` → `backend/.env` and edit as needed.

| Variable | Default | Notes |
|----------|---------|-------|
| `DEBUG` | `True` | Set `False` in production |
| `DJANGO_SECRET_KEY` | dev value | **Change in production** |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,0.0.0.0` | Add your domain in prod |
| `USE_CLOUD_SQL` | `False` | `True` → PostgreSQL via Cloud SQL |
| `DB_HOST` | — | Required when `USE_CLOUD_SQL=True` |
| `DB_PORT` | `5432` | |
| `DB_USER` / `DB_PASSWORD` / `DB_NAME` | — | Required when `USE_CLOUD_SQL=True` |
| `USE_GCP` | `False` | `True` → real BigQuery / GCS / Cloud Tasks calls |
| `GCP_PROJECT_IDS` | `primary-test-project,...` | Comma-separated list of GCP project IDs |
| `GCP_PRIMARY_PROJECT` | `primary-test-project` | Project that hosts the Cloud Tasks queue |
| `CLOUD_TASKS_QUEUE` | `default` | GCP queue name |
| `CLOUD_TASKS_LOCATION` | `us-central1` | Queue region |
| `TASK_HANDLER_URL` | `http://localhost:8000/api/process/process_upload/` | Must be publicly reachable when `USE_GCP=True`; use ngrok locally |
| `GOOGLE_APPLICATION_CREDENTIALS` | — | Path to service-account JSON, or omit to use ADC |

---

## 4. Django Management Commands

```bash
# Apply migrations
python manage.py migrate

# Seed demo projects, accounts, datasources
python manage.py init_sample_data

# Remove any orphaned BigQuery staging tables
python manage.py cleanup_bq_staging_tables

# Create a superuser for the admin panel
python manage.py createsuperuser
```

---

## 5. Key Modules

### `core/gcp_manager.py`

All GCP interactions are isolated here. When `USE_GCP=False` the managers are never instantiated (views check the flag first).

| Class / Function | Purpose |
|-----------------|---------|
| `BigQueryManager(project_id)` | `create_dataset`, `create_table`, `load_from_gcs`, `delete_rows_by_upload_id`, `delete_table`, `delete_dataset` |
| `CloudStorageManager(project_id)` | `create_bucket`, `upload_file`, `delete_file`, `delete_folder`, `delete_bucket` |
| `CloudTasksManager(project_id)` | `create_task` — enqueues a Cloud Tasks HTTP POST |
| `inject_metadata_into_csv(file, upload_id)` | Appends `_upload_id`, `_uploaded_at`, `_upload_file_name` columns to every row before GCS upload |

### `core/csv_validator.py`

Pre-upload validation gate — runs **before** any GCS or BigQuery operation.

```python
from core.csv_validator import CSVValidator

validator = CSVValidator(datasource.schema)   # schema = {"columns": [...]}
is_valid, errors = validator.validate_file(file_obj)
# is_valid: bool
# errors:   List[str] — human-readable messages
```

What it checks:
- All `REQUIRED` columns are present in the CSV header
- No duplicate column headers
- Per-cell data-type validation: `INTEGER`, `FLOAT64`, `BOOLEAN`, `DATE`, `TIMESTAMP`, `STRING`
- Empty values in `REQUIRED` columns are rejected
- Extra columns not in the schema are **allowed** (logged as a warning)

### `core/deletion_service.py`

Atomic delete operations — removes DB records and GCP resources in a single transaction.

| Function | What it deletes |
|----------|----------------|
| `delete_file_upload(id)` | FileUpload row + GCS file + BigQuery rows matching `_upload_id` |
| `delete_datasource(id)` | DataSource + all its FileUploads + GCS folder + BQ table |
| `delete_account(id)` | Account + all DataSources + GCS bucket + BQ dataset |

---

## 6. Tests

Tests live in `core/tests/` and use Django's built-in test runner (no extra dependencies).

### Test modules

| Module | What it tests |
|--------|--------------|
| `test_models.py` | ORM model creation, unique constraints, status progressions for all 4 models |
| `test_csv_validator.py` | `CSVValidator` — header checks, all data types, nullable/required handling, duplicate headers, extra columns |
| `test_file_upload_views.py` | `FileUploadViewSet.create()` — validation gate rejects bad CSVs before GCS, accepts valid files, schemaless datasource bypasses validation |

### Running tests

```bash
cd backend

# All tests (GCP calls are never made — USE_GCP=False)
USE_GCP=False python manage.py test core.tests

# Individual modules
USE_GCP=False python manage.py test core.tests.test_models
USE_GCP=False python manage.py test core.tests.test_csv_validator
USE_GCP=False python manage.py test core.tests.test_file_upload_views

# Verbose output (shows each test name)
USE_GCP=False python manage.py test core.tests -v 2
```

**Expected:** `28 tests, 0 failures, 0 errors`

### Test coverage by class

**`TestCSVValidatorHeaders`**
- `test_valid_headers_pass`
- `test_missing_required_column_fails`
- `test_duplicate_headers_fail`
- `test_extra_columns_are_allowed`
- `test_empty_file_fails`

**`TestCSVValidatorDataTypes`**
- `test_valid_integers_pass` / `test_invalid_integer_fails`
- `test_valid_floats_pass` / `test_invalid_float_fails`
- `test_valid_booleans_pass` / `test_invalid_boolean_fails`
- `test_valid_dates_pass` / `test_invalid_date_fails`
- `test_empty_nullable_field_passes`
- `test_empty_required_field_fails`

**`TestValidationGate`** (view integration)
- `test_valid_csv_returns_201` — patches `CloudStorageManager` and `CloudTasksManager`
- `test_missing_required_column_returns_400`
- `test_invalid_integer_returns_400`
- `test_extra_columns_are_accepted`

**`TestUploadWithoutSchema`** (view integration)
- `test_any_csv_accepted_when_no_schema` — datasource with empty schema skips validation

### Notes for test authors

- GCP managers are patched with `@patch("core.views.CloudStorageManager", autospec=True)` — no credentials needed
- Build request objects with `RequestFactory`, then set `request.data` and `request.FILES` manually (avoids the DRF multipart parser consuming the file pointer)
- `DataSource.schema` is `NOT NULL` in the DB — use `schema={}` (empty dict) when you want a schemaless datasource
- `USE_GCP=False` env var must be set; the test command above sets it inline

---

## 7. Logging

Log files are written to `backend/logs/` (created automatically, git-ignored).

| File | Content |
|------|---------|
| `django.log` | Standard Django request/error log |
| `gcp_operations.log` | Detailed trace of every GCP operation: account/datasource creation, file uploads, deletions |

Watch GCP operations in real time:

```bash
tail -f backend/logs/gcp_operations.log
```

Logging is configured in `data_storage_app/settings.py`. The `core` logger level is `DEBUG` in development, so you see full operation traces including which BQ dataset/table/bucket is being created.

---

## 8. Django Admin

The admin panel at **http://localhost:8000/admin/** gives direct DB access to all models.

Default credentials (created by `init_sample_data`):  
User: `admin` / Password: `admin123`  
**Change these before any public deployment.**

Registered models: `GCPProject`, `Account`, `DataSource`, `FileUpload`, `CloudTaskJob`
