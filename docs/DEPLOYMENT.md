# Deployment Guide

## Target Environments

| Environment | Database | GCP | How |
|-------------|----------|-----|-----|
| Local dev | SQLite | Mocked | `python manage.py runserver` |
| Local full-stack | PostgreSQL (Docker) | Optional | `docker-compose.prod.yml` |
| Cloud Run | Cloud SQL (PostgreSQL) | Real | `gcloud run deploy` |
| App Engine | Cloud SQL | Real | `gcloud app deploy` |

---

## Prerequisites

1. GCP project with billing enabled
2. `gcloud` CLI installed and authenticated: `gcloud auth login`
3. Service account created with correct IAM roles (see [CONFIGURATION.md](./CONFIGURATION.md))
4. Required APIs enabled (one-time):

```bash
gcloud services enable \
  run.googleapis.com \
  bigquery.googleapis.com \
  storage-api.googleapis.com \
  cloudtasks.googleapis.com \
  sqladmin.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com
```

---

## 1. GCP Infrastructure Setup

### Cloud SQL (PostgreSQL)

```bash
export PROJECT_ID="your-project-id"
export REGION="us-central1"

# Create instance
gcloud sql instances create data-storage-db \
  --database-version=POSTGRES_15 \
  --tier=db-f1-micro \
  --region=$REGION \
  --project=$PROJECT_ID

# Create database and user
gcloud sql databases create data_storage_app --instance=data-storage-db
gcloud sql users create django --instance=data-storage-db --password=<strong-password>
```

### Cloud Tasks Queue

```bash
gcloud tasks queues create default --location=$REGION
```

### Cloud Storage Buckets

Buckets are created **automatically** when accounts are created (when `USE_GCP=True`). No manual setup needed.

### BigQuery Datasets

Datasets are created **automatically** when accounts are created (when `USE_GCP=True`).

---

## 2. Deploy Backend to Cloud Run

```bash
export SERVICE_NAME="tabular-storage-api"
export SA_EMAIL="data-storage-app@${PROJECT_ID}.iam.gserviceaccount.com"

gcloud run deploy $SERVICE_NAME \
  --source backend/ \
  --region $REGION \
  --allow-unauthenticated \
  --service-account $SA_EMAIL \
  --memory=1Gi \
  --cpu=1 \
  --timeout=120 \
  --set-env-vars="\
DEBUG=False,\
USE_GCP=True,\
USE_CLOUD_SQL=True,\
GCP_PROJECT_IDS=${PROJECT_ID},\
GCP_PRIMARY_PROJECT=${PROJECT_ID},\
CLOUD_TASKS_QUEUE=default,\
CLOUD_TASKS_LOCATION=${REGION},\
DB_HOST=/cloudsql/${PROJECT_ID}:${REGION}:data-storage-db,\
DB_NAME=data_storage_app,\
DB_USER=django,\
DB_PASSWORD=<strong-password>,\
DJANGO_SECRET_KEY=<generated-secret>,\
ALLOWED_HOSTS=<your-service-url>.run.app"
```

After deploy, set `TASK_HANDLER_URL` to the Cloud Run service URL:

```bash
CLOUD_RUN_URL=$(gcloud run services describe $SERVICE_NAME --region=$REGION --format='value(status.url)')

gcloud run services update $SERVICE_NAME --region=$REGION \
  --update-env-vars="TASK_HANDLER_URL=${CLOUD_RUN_URL}/api/process/process_upload/"
```

### Run database migrations (one-time after first deploy)

```bash
gcloud run jobs create migrate-job \
  --image gcr.io/${PROJECT_ID}/${SERVICE_NAME} \
  --region $REGION \
  --service-account $SA_EMAIL \
  --set-env-vars="USE_CLOUD_SQL=True,USE_GCP=True,DB_HOST=/cloudsql/${PROJECT_ID}:${REGION}:data-storage-db"

gcloud run jobs execute migrate-job --region $REGION --wait
```

---

## 3. Deploy Frontend to Cloud Run

```bash
gcloud run deploy tabular-storage-ui \
  --source ui/ \
  --region $REGION \
  --allow-unauthenticated \
  --set-env-vars="VITE_API_BASE_URL=${CLOUD_RUN_URL}/api"
```

Or build a static bundle and host on Firebase Hosting / Vercel / Netlify:

```bash
cd ui
VITE_API_BASE_URL=https://<backend-url>/api npm run build
# Deploy dist/ to your static host
```

---

## 4. App Engine Alternative

The `backend/app.yaml` is included for App Engine Standard deployment:

```bash
cd backend
# Update app.yaml with real project/credentials values
gcloud app deploy app.yaml
```

---

## 5. Cross-Project Access

To allow the service account from `PROJECT_A` to access resources in `PROJECT_B`:

```bash
SA_EMAIL="data-storage-app@${PROJECT_A}.iam.gserviceaccount.com"

gcloud projects add-iam-policy-binding PROJECT_B \
  --member="serviceAccount:${SA_EMAIL}" \
  --role=roles/bigquery.dataEditor

gcloud projects add-iam-policy-binding PROJECT_B \
  --member="serviceAccount:${SA_EMAIL}" \
  --role=roles/storage.objectAdmin
```

Then add `PROJECT_B` to `GCP_PROJECT_IDS` in your environment config.

---

## Monitoring

```bash
# Live Cloud Run logs
gcloud run services logs tail $SERVICE_NAME --region=$REGION

# Cloud Tasks queue status
gcloud tasks queues describe default --location=$REGION
```

---

## Cleanup

```bash
gcloud run services delete $SERVICE_NAME --region=$REGION
gcloud run services delete tabular-storage-ui --region=$REGION
gcloud sql instances delete data-storage-db --project=$PROJECT_ID
gcloud tasks queues delete default --location=$REGION
gcloud iam service-accounts delete $SA_EMAIL
```
