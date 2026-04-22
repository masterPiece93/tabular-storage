# Architecture

## System Overview

```
┌────────────────────┐         ┌───────────────────────────┐
│  React UI           │  HTTP   │  Django REST API           │
│  (Vite · :3000)    │◄───────►│  (DRF · :8000)            │
└────────────────────┘         └────────────┬──────────────┘
                                            │
                               ┌────────────┼────────────┐
                               ▼            ▼            ▼
                          BigQuery    Cloud Storage  Cloud Tasks
                          (datasets   (buckets /    (async jobs)
                           / tables)   folders)
                               │
                          ┌────┴────┐
                          │SQLite / │
                          │Postgres │
                          └─────────┘
```

**Dev mode** (`USE_GCP=False`): all GCP calls are skipped; SQLite is used.  
**Prod mode** (`USE_GCP=True`): real GCP services + PostgreSQL (via Cloud SQL or Docker Compose).

---

## Data Hierarchy

```
GCPProject
  └── Account           (has a BQ dataset + GCS bucket)
        └── DataSource  (has a BQ table + GCS folder + JSON schema)
              └── FileUpload  (tracks one uploaded file through the pipeline)
                    └── CloudTaskJob  (one-to-one with FileUpload)
```

---

## Data Models

### GCPProject
| Field | Type | Notes |
|-------|------|-------|
| id | PK | |
| name | String | unique |
| gcp_project_id | String | unique, the real GCP project ID |
| description | Text | optional |
| is_active | Boolean | |
| created_by | FK → User | nullable |
| created_at / updated_at | DateTime | |

### Account
| Field | Type | Notes |
|-------|------|-------|
| id | PK | |
| project | FK → GCPProject | |
| name | String | unique per project |
| description | Text | optional |
| bq_dataset_name | String | **auto-generated** — `account_{id}_{name}` |
| gcs_bucket_name | String | **auto-generated** — `account-{id}-{name}` |
| is_active | Boolean | |

### DataSource
| Field | Type | Notes |
|-------|------|-------|
| id | PK | |
| account | FK → Account | |
| name | String | unique per account |
| bq_table_name | String | **auto-generated** — `table_{id}_{name}` |
| gcs_folder_path | String | **auto-generated** — `datasource/{id}/{name}/` |
| schema | JSON | columns: name, type, mode, description |
| schema_version | Int | increments on update |

### FileUpload
| Field | Type | Notes |
|-------|------|-------|
| id | PK | |
| upload_id | UUID | stable identifier injected into CSV rows |
| datasource | FK → DataSource | |
| file_name | String | original filename |
| file_size | Int | bytes |
| gcs_path | String | unique, full GCS object path |
| status | Enum | see pipeline below |
| rows_uploaded / rows_failed | Int | |
| error_message | Text | nullable |
| uploaded_at / completed_at | DateTime | |

### CloudTaskJob
| Field | Type | Notes |
|-------|------|-------|
| id | PK | |
| file_upload | FK → FileUpload | one-to-one |
| cloud_task_name | String | GCP task name |
| status | Enum | PENDING / RUNNING / COMPLETED / FAILED |

---

## File Upload Pipeline

```
User clicks Upload
       │
       ▼
① File type check (.csv / .xls / .xlsx)
       │  fails → HTTP 400, nothing written
       ▼
② CSVValidator.validate_file()
   • All required columns present?
   • Data types compatible with schema?
       │  fails → HTTP 400, nothing written
       ▼
③ FileUpload DB record created  (status = PENDING)
       │
       ▼
④ inject_metadata_into_csv()
   Appends 3 columns to every row:
     _upload_id       = FileUpload.upload_id  (UUID)
     _uploaded_at     = UTC timestamp
     _upload_file_name = original filename
       │
       ▼
⑤ Enriched CSV → Cloud Storage              (status = UPLOADED_TO_GCS)
   Path: gs://{bucket}/datasource/{id}/{name}/{timestamp}_{filename}
       │
       ▼
⑥ Cloud Task enqueued → calls /api/process/process_upload/
       │
       ▼  (background)
⑦ BigQueryManager.load_from_gcs()
   WRITE_APPEND into existing table
   autodetect=False  (uses table schema from DataSource)
       │
       ├─ success → status = COMPLETED, rows_uploaded updated
       └─ failure → status = FAILED, error_message updated
```

> **Schema validation is a pre-flight gate.**  
> A file that fails step ② never touches GCS or BigQuery.  
> Step ⑦ failures (BQ type enforcement) leave the file in GCS but mark the upload FAILED.

---

## GCP Resource Naming Convention

All names are derived deterministically so cross-project references are stable:

| Resource | Pattern | Example |
|----------|---------|---------|
| BQ Dataset | `account_{id}_{name_normalized}` | `account_3_finance` |
| GCS Bucket | `account-{id}-{name-normalized}` | `account-3-finance` |
| BQ Table | `table_{id}_{name_normalized}` | `table_7_sales_txns` |
| GCS Folder | `datasource/{id}/{name_normalized}/` | `datasource/7/sales_txns/` |

`name_normalized` = lowercase, spaces/special chars replaced with `_` (dataset) or `-` (bucket).

---

## Multi-Project GCP Access

A single service account in the **primary project** can access resources in **secondary projects** as long as it
is granted the relevant IAM roles in each secondary project.

```
Primary Project (service account lives here)
  ├── bigquery.dataEditor + bigquery.jobUser
  ├── storage.objectAdmin
  └── cloudtasks.taskRunner

Secondary Project (grant cross-project access)
  ├── bigquery.dataEditor  (granted to primary SA)
  └── storage.objectAdmin  (granted to primary SA)
```

Resources are addressed by their full identifiers:
- BigQuery: `{project_id}.{dataset}.{table}`
- Cloud Storage: `gs://{bucket}/{path}`

---

## Frontend Architecture

```
App.tsx  (React Router)
  ├── /                           → ProjectsPage
  ├── /project/:id/accounts       → ProjectAccountsPage
  ├── /project/:id/account/:id    → AccountDetailPage
  └── /account/:id/datasource/:id → DataSourceDetailPage / FileUploadPage
```

**State management:** Zustand (`src/store/appStore.ts`)  
**API client:** Axios with base URL from `VITE_API_BASE_URL` env var (`src/lib/api-client.ts`)  
**UI components:** shared primitives in `src/components/ui/index.tsx`  
**Status polling:** 3-second interval on the FileUpload list when any upload is in a non-terminal state

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, Django 4.2, Django REST Framework 3.14 |
| Frontend | React 18, TypeScript 5, Vite 5, TailwindCSS 3, Zustand 4 |
| Database | SQLite (dev) / PostgreSQL 15 (prod) |
| GCP | google-cloud-bigquery, google-cloud-storage, google-cloud-tasks |
| Deployment | Docker, Docker Compose, Google Cloud Run / App Engine |
| Proxy / DB viewer | Nginx (prod), CloudBeaver (prod) |
