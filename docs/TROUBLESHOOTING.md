# Troubleshooting

## Backend

### `pip install -r requirements.txt` fails

**Symptom:** `Could not find a version that satisfies the requirement google-cloud-sql-connector`

**Fix — install step by step:**
```bash
source venv3-11/bin/activate
pip install --upgrade pip setuptools wheel
pip install Django==4.2.8 djangorestframework==3.14.0
pip install google-cloud-bigquery google-cloud-storage google-cloud-tasks
pip install psycopg2-binary python-dotenv openpyxl pandas gunicorn
```

**Alternative — skip SQL connector (local dev only):**
```bash
pip install Django djangorestframework google-cloud-bigquery \
  google-cloud-storage google-cloud-tasks python-dotenv openpyxl pandas gunicorn
```

---

### Server starts but API returns 500

1. Check that migrations have been applied:
   ```bash
   python manage.py migrate
   ```
2. Check logs:
   ```bash
   tail -f backend/logs/django.log
   ```

---

### GCP operations fail (`USE_GCP=True`)

**BigQuery / GCS permission denied:**
- Ensure the service account has `bigquery.dataEditor`, `bigquery.jobUser`, `storage.objectAdmin`.
- For cross-project access, verify the SA is granted roles **in each secondary project** (see [DEPLOYMENT.md](./DEPLOYMENT.md)).

**Cloud Tasks tasks are created but callback never fires (local dev):**
- The callback URL must be publicly reachable. Use ngrok:
  ```bash
  docker run -it -p 4040:4040 --network="host" \
    -e NGROK_AUTHTOKEN=<token> ngrok/ngrok:latest http localhost:8000
  ./get_ngrok_url.sh
  ```
- Set `TASK_HANDLER_URL=https://<ngrok-url>/api/process/process_upload/` and restart Django.

**`GOOGLE_APPLICATION_CREDENTIALS` not set:**
```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"
# or use ADC:
gcloud auth application-default login
```

---

### Upload status stuck at `UPLOADED_TO_GCS`

The Cloud Task was enqueued but the callback did not fire.
- Check `TASK_HANDLER_URL` is correct and reachable.
- Check Cloud Tasks queue in the GCP console for errors.
- Trigger manually:
  ```bash
  curl -X POST http://localhost:8000/api/process/process_upload/ \
    -H "Content-Type: application/json" \
    -d '{"file_upload_id": 1}'
  ```

---

### Upload fails with `Schema validation error`

The uploaded CSV does not match the DataSource schema.

- Check that all `REQUIRED` columns are present in the CSV header.
- Column names are **case-sensitive**.
- Confirm data types: dates must be `YYYY-MM-DD`, floats must not include currency symbols.

The metadata columns `_upload_id`, `_uploaded_at`, `_upload_file_name` are injected automatically — **do not include them** in your CSV.

---

## Frontend

### `npm run dev` — blank page / "Cannot GET /"

Ensure Django is running on port 8000 before starting the UI.

```bash
curl http://localhost:8000/api/projects/   # should return []
```

---

### API calls fail with CORS errors (production)

Add `django-cors-headers` to `requirements.txt` and configure in `settings.py`:

```python
INSTALLED_APPS = [..., 'corsheaders']
MIDDLEWARE = ['corsheaders.middleware.CorsMiddleware', ...]
CORS_ALLOWED_ORIGINS = ['https://your-frontend-domain.com']
```

---

### Port 3000 already in use

```bash
npm run dev -- --port 3001
```

Or find and kill the process:
```bash
lsof -ti :3000 | xargs kill
```

---

### `node_modules` errors / missing packages

```bash
rm -rf ui/node_modules ui/package-lock.json
npm install
```

---

## Docker

### Container exits immediately

```bash
docker compose -f docker-compose.full.yml logs web
```

Common cause: missing or malformed `.env` file. Re-copy from `.env.example`.

### CloudBeaver cannot connect to PostgreSQL

**Inside Docker**, services must use Docker network hostnames, **not** `localhost`:

| Setting | Value |
|---------|-------|
| Host | `postgres` (Docker service name) |
| Port | `5432` (internal) |
| User | `django_user` |
| Database | `cross_platform` |

> From your **host machine**, PostgreSQL is reachable at `localhost:5433`.

---

## Verifying the Full Stack Works

```bash
# 1. Backend
curl http://localhost:8000/api/projects/         # → []

# 2. Trigger an upload pipeline (requires USE_GCP=False for mock)
curl -X POST http://localhost:8000/api/projects/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Test", "gcp_project_id": "test-123"}'

# 3. Frontend loads
open http://localhost:3000

# 4. GCP logging (when USE_GCP=True)
tail -f backend/logs/gcp_operations.log
```
