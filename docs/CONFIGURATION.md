# Configuration Reference

## Environment Files

| File | Used by | Purpose |
|------|---------|---------|
| `backend/.env` | Django (local) | Backend config — copy from `.env.example` |
| `backend/.env.example` | — | Template with safe defaults |
| `.env` | Docker Compose full stack | Root-level ngrok + GCP overrides |
| `.env.example` | — | Template |
| `.env.prod` | docker-compose.prod.yml | Production secrets |
| `.env.prod.example` | — | Template |

---

## `backend/.env` — All Variables

```env
# ── Django ──────────────────────────────────────────────────
DEBUG=True
DJANGO_SECRET_KEY=dev-secret-key-change-in-production
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0
DJANGO_SETTINGS_MODULE=data_storage_app.settings

# ── Database ─────────────────────────────────────────────────
# SQLite (default for local dev, no extra setup needed)
USE_CLOUD_SQL=False

# PostgreSQL (set USE_CLOUD_SQL=True and fill these)
# DB_HOST=localhost
# DB_PORT=5432
# DB_USER=postgres
# DB_PASSWORD=postgres
# DB_NAME=data_storage_db

# ── GCP ──────────────────────────────────────────────────────
USE_GCP=False                           # True → real GCP calls
GCP_PROJECT_IDS=primary-project,secondary-project
GCP_PRIMARY_PROJECT=primary-project     # hosts Cloud Tasks queue

# Credentials (choose one):
# GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json   # explicit SA key
# (or) leave unset to use Application Default Credentials (gcloud auth)

# ── Cloud Tasks ──────────────────────────────────────────────
CLOUD_TASKS_QUEUE=default
CLOUD_TASKS_LOCATION=us-central1
TASK_HANDLER_URL=http://localhost:8000/api/process/process_upload/
# For local GCP testing use ngrok:
# TASK_HANDLER_URL=https://abc123.ngrok-free.app/api/process/process_upload/
```

---

## `.env.prod` — Production Secrets (docker-compose.prod.yml)

```env
# ── ngrok ──────────────────────────────────────────────────
NGROK_AUTHTOKEN=your-ngrok-authtoken

# ── Django ──────────────────────────────────────────────────
DJANGO_SECRET_KEY=<generate with: python -c "import secrets; print(secrets.token_hex(50))">
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1

# ── PostgreSQL ───────────────────────────────────────────────
POSTGRES_DB=cross_platform
POSTGRES_USER=django_user
POSTGRES_PASSWORD=<strong-password>

# ── GCP ──────────────────────────────────────────────────────
USE_GCP=True
GCP_PROJECT_IDS=primary-project-123,secondary-project-456
GCP_PRIMARY_PROJECT=primary-project-123
CLOUD_TASKS_QUEUE=default
CLOUD_TASKS_LOCATION=us-central1
TASK_HANDLER_URL=https://<ngrok-url>.ngrok-free.app/api/process/process_upload/

# ── CloudBeaver ──────────────────────────────────────────────
CB_ADMIN_PASSWORD=<strong-password>
```

---

## Schema Format

DataSource schemas are stored as JSON and validated before each upload.

### Column definition

```json
{
  "name": "column_name",
  "type": "STRING",
  "mode": "REQUIRED",
  "description": "Optional human-readable description"
}
```

**Supported `type` values** (maps to BigQuery types):
`STRING` · `INTEGER` · `FLOAT64` · `BOOLEAN` · `DATE` · `TIMESTAMP` · `TIME` · `BYTES`

**Supported `mode` values:**
`REQUIRED` · `NULLABLE` · `REPEATED`

### Full schema example — Sales Transactions

```json
{
  "columns": [
    {"name": "transaction_id",   "type": "STRING",  "mode": "REQUIRED"},
    {"name": "transaction_date", "type": "DATE",    "mode": "REQUIRED"},
    {"name": "amount",           "type": "FLOAT64", "mode": "REQUIRED"},
    {"name": "quantity",         "type": "INTEGER", "mode": "REQUIRED"},
    {"name": "product_id",       "type": "STRING",  "mode": "REQUIRED"},
    {"name": "region",           "type": "STRING",  "mode": "NULLABLE"},
    {"name": "customer_id",      "type": "STRING",  "mode": "NULLABLE"},
    {"name": "payment_method",   "type": "STRING",  "mode": "NULLABLE"},
    {"name": "status",           "type": "STRING",  "mode": "NULLABLE"}
  ]
}
```

### Matching CSV

```csv
transaction_id,transaction_date,amount,quantity,product_id,region,customer_id,payment_method,status
TRX001,2026-04-01,150.50,2,PROD001,US-WEST,CUST001,CREDIT_CARD,COMPLETED
TRX002,2026-04-01,89.99,1,PROD002,US-EAST,CUST002,DEBIT_CARD,COMPLETED
```

> **Metadata columns injected automatically** — do not include in your CSV:  
> `_upload_id`, `_uploaded_at`, `_upload_file_name`

---

## Django Settings Highlights (`data_storage_app/settings.py`)

### CORS
CORS is currently disabled. If you deploy the frontend to a separate origin, add `django-cors-headers` and configure `CORS_ALLOWED_ORIGINS`.

### Logging
Logs are written to:
- `backend/logs/django.log` — general Django logs
- `backend/logs/gcp_operations.log` — GCP operation traces (account/datasource creation, uploads)

Watch GCP logs in real time:
```bash
tail -f backend/logs/gcp_operations.log
```

### File Upload Size
Default Django `DATA_UPLOAD_MAX_MEMORY_SIZE` applies. For large CSV files increase this in `settings.py`:
```python
DATA_UPLOAD_MAX_MEMORY_SIZE = 104857600   # 100 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 104857600
```

---

## GCP Service Account Permissions Script

```bash
#!/bin/bash
PROJECT_ID="my-primary-project"
SA="data-storage-app"
SECONDARY_PROJECT="my-secondary-project"

# Create SA
gcloud iam service-accounts create $SA \
  --display-name="Tabular Storage App" \
  --project=$PROJECT_ID

SA_EMAIL="${SA}@${PROJECT_ID}.iam.gserviceaccount.com"

# Primary project roles
for ROLE in \
  roles/bigquery.dataEditor \
  roles/bigquery.jobUser \
  roles/storage.objectAdmin \
  roles/cloudtasks.taskRunner \
  roles/cloudsql.client; do
  gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" --role=$ROLE
done

# Cross-project roles (secondary project)
for ROLE in roles/bigquery.dataEditor roles/storage.objectAdmin; do
  gcloud projects add-iam-policy-binding $SECONDARY_PROJECT \
    --member="serviceAccount:${SA_EMAIL}" --role=$ROLE
done

# Download key (or use Workload Identity on Cloud Run instead)
gcloud iam service-accounts keys create key.json \
  --iam-account=$SA_EMAIL
```
