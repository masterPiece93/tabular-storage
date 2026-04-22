# API Reference

**Base URL (local):** `http://localhost:8000/api/`  
**Base URL (prod):** `https://<your-cloud-run-url>.run.app/api/`

All request and response bodies are JSON.  
Error responses: `{"error": "description"}`

> **Authentication:** currently open (no token required). For production, add JWT or API key middleware.

---

## GCP Projects

### `GET /api/projects/`
List all projects.

**Response 200:**
```json
[
  {
    "id": 1,
    "name": "My Company",
    "gcp_project_id": "my-company-prod",
    "description": "...",
    "is_active": true,
    "created_at": "2026-04-01T10:00:00Z"
  }
]
```

### `POST /api/projects/`
Create a project.

**Body:**
```json
{
  "name": "My Company",
  "gcp_project_id": "my-company-prod",
  "description": "Optional"
}
```
**Response 201:** project object.

### `GET /api/projects/{id}/`
Get project details. **Response 200:** project object.

### `DELETE /api/projects/{id}/`
Delete project. **Response 204.**

---

## Accounts

### `GET /api/accounts/?project_id={id}`
List accounts for a project.

**Response 200:**
```json
[
  {
    "id": 1,
    "project": 1,
    "project_name": "My Company",
    "name": "Finance",
    "description": "...",
    "bq_dataset_name": "account_1_finance",
    "gcs_bucket_name": "account-1-finance",
    "is_active": true,
    "created_at": "2026-04-01T10:00:00Z"
  }
]
```

### `POST /api/accounts/`
Create an account. BQ dataset and GCS bucket names are **auto-generated**.

**Body:**
```json
{
  "project": 1,
  "name": "Finance",
  "description": "Optional"
}
```
**Response 201:** account object (including auto-generated `bq_dataset_name` and `gcs_bucket_name`).

> When `USE_GCP=True`, the BQ dataset and GCS bucket are **actually created** in GCP.

### `GET /api/accounts/{id}/`
Get account details. **Response 200:** account object.

### `DELETE /api/accounts/{id}/`
Delete account. **Response 204.**

---

## DataSources

### `GET /api/datasources/?account_id={id}`
List datasources for an account.

### `POST /api/datasources/`
Create a datasource. BQ table name and GCS folder path are **auto-generated**.

**Body:**
```json
{
  "account": 1,
  "name": "Sales Transactions",
  "description": "Optional",
  "schema": {
    "columns": [
      {"name": "transaction_id", "type": "STRING",  "mode": "REQUIRED"},
      {"name": "amount",         "type": "FLOAT64", "mode": "REQUIRED"},
      {"name": "transaction_date","type": "DATE",   "mode": "REQUIRED"},
      {"name": "region",         "type": "STRING",  "mode": "NULLABLE"}
    ]
  }
}
```

Supported BigQuery types: `STRING`, `INTEGER`, `FLOAT64`, `BOOLEAN`, `DATE`, `TIMESTAMP`, `TIME`, `BYTES`.  
Supported modes: `REQUIRED`, `NULLABLE`, `REPEATED`.

**Response 201:** datasource object including auto-generated `bq_table_name` and `gcs_folder_path`.

### `GET /api/datasources/{id}/`
Get datasource details including full schema. **Response 200.**

### `POST /api/datasources/{id}/update_schema/`
Replace the schema (increments `schema_version`).

**Body:** `{"schema": { "columns": [...] }}`

### `DELETE /api/datasources/{id}/`
Delete datasource. **Response 204.**

---

## File Uploads

### `GET /api/uploads/?datasource_id={id}`
List uploads for a datasource.

**Response 200:**
```json
[
  {
    "id": 1,
    "upload_id": "550e8400-e29b-41d4-a716-446655440000",
    "datasource": 1,
    "datasource_name": "Sales Transactions",
    "file_name": "sales_april.csv",
    "file_size": 102400,
    "gcs_path": "datasource/1/sales_transactions/2026-04-01T10:00:00_sales_april.csv",
    "status": "COMPLETED",
    "rows_uploaded": 1000,
    "rows_failed": 0,
    "error_message": null,
    "uploaded_at": "2026-04-01T10:00:00Z",
    "completed_at": "2026-04-01T10:02:00Z"
  }
]
```

**Status values:**

| Status | Meaning |
|--------|---------|
| `PENDING` | DB record created, upload in progress |
| `UPLOADED_TO_GCS` | File in Cloud Storage, Cloud Task enqueued |
| `PROCESSING` | BigQuery load job running |
| `COMPLETED` | Data loaded into BigQuery |
| `FAILED` | Error — see `error_message` |

### `POST /api/uploads/upload/`
Upload a file. **Multipart form-data.**

**Accepted file types:** `.csv`, `.xls`, `.xlsx`

```bash
curl -X POST http://localhost:8000/api/uploads/upload/ \
  -F "datasource_id=1" \
  -F "file=@sales_april.csv"
```

**Response 201:** upload object with `status=PENDING`.

> If the file fails schema validation, HTTP 400 is returned and nothing is written to GCS or BigQuery.

### `GET /api/uploads/{id}/`
Get upload status and details. **Response 200.**

### `DELETE /api/uploads/{id}/`
Delete the upload **record** from the database.  
⚠️ Does **not** delete the file from GCS or the rows already loaded into BigQuery.

---

## Cloud Task Callback

### `POST /api/process/process_upload/`
Called by Google Cloud Tasks (not intended for direct use).  
Performs the GCS → BigQuery load and updates the upload status.

---

## Complete Workflow Example (curl)

```bash
# 1. Create project
curl -s -X POST http://localhost:8000/api/projects/ \
  -H "Content-Type: application/json" \
  -d '{"name": "ACME Corp", "gcp_project_id": "acme-prod-123"}' | jq .

# 2. Create account
curl -s -X POST http://localhost:8000/api/accounts/ \
  -H "Content-Type: application/json" \
  -d '{"project": 1, "name": "Finance"}' | jq .

# 3. Create datasource with schema
curl -s -X POST http://localhost:8000/api/datasources/ \
  -H "Content-Type: application/json" \
  -d '{
    "account": 1,
    "name": "Transactions",
    "schema": {
      "columns": [
        {"name": "id",     "type": "STRING",  "mode": "REQUIRED"},
        {"name": "amount", "type": "FLOAT64", "mode": "REQUIRED"},
        {"name": "date",   "type": "DATE",    "mode": "REQUIRED"}
      ]
    }
  }' | jq .

# 4. Upload file
curl -s -X POST http://localhost:8000/api/uploads/upload/ \
  -F "datasource_id=1" \
  -F "file=@test_files/test1.csv" | jq .

# 5. Poll upload status
curl -s http://localhost:8000/api/uploads/1/ | jq .status
```
