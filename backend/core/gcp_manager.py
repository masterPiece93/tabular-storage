"""
GCP integration utilities for BigQuery, Cloud Storage, and Cloud Tasks.
"""

import os
import csv
import logging
import tempfile
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# CSV metadata injection utility
# ──────────────────────────────────────────────────────────────────────────────

def inject_metadata_into_csv(
    input_path: str,
    output_path: str,
    upload_id: str,
    file_name: str,
) -> None:
    """
    Read a CSV at *input_path* and write a new CSV at *output_path* that has
    three extra columns appended to every row:

        _upload_id   – the FileUpload.upload_id UUID (links rows to an upload)
        _uploaded_at – ISO-8601 UTC timestamp of when the injection happened
        _file_name   – the original file name

    The column ORDER must match the tail of BigQueryManager.METADATA_COLUMNS
    so that a direct WRITE_APPEND load lands them in the correct BQ columns.
    """
    uploaded_at = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')

    with open(input_path, 'r', newline='', encoding='utf-8-sig') as infile, \
         open(output_path, 'w', newline='', encoding='utf-8') as outfile:

        reader = csv.reader(infile)
        writer = csv.writer(outfile)

        # Header row
        header = next(reader)
        writer.writerow(header + ['_upload_id', '_uploaded_at', '_upload_file_name'])

        # Data rows — append metadata values to every row
        for row in reader:
            writer.writerow(row + [upload_id, uploaded_at, file_name])

    logger.info(
        f"[METADATA INJECT] Enriched CSV written to {output_path} "
        f"(upload_id={upload_id}, file={file_name})"
    )


class BigQueryManager:
    """Manages BigQuery operations across multiple GCP projects."""

    def __init__(self, project_id: str):
        self.project_id = project_id
        self.use_gcp = os.getenv('USE_GCP', 'False') == 'True'
        # Stores the row count from the most recent load_from_gcs call
        self.last_output_rows: int = 0
        
        if self.use_gcp:
            try:
                from google.cloud import bigquery
                self.client = bigquery.Client(project=project_id)
            except Exception as e:
                logger.error(f"Failed to initialize BigQuery client: {e}")
                self.client = None
        else:
            self.client = None

    # Metadata columns automatically added to every BigQuery table
    # These are used to uniquely identify each upload and enable row-level deletion
    METADATA_COLUMNS = [
        {
            'name': '_upload_id',
            'type': 'STRING',
            'mode': 'NULLABLE',
            'description': 'Unique upload identifier — links rows to a specific FileUpload record',
        },
        {
            'name': '_uploaded_at',
            'type': 'TIMESTAMP',
            'mode': 'NULLABLE',
            'description': 'Timestamp when the file was loaded into BigQuery',
        },
        {
            'name': '_upload_file_name',
            'type': 'STRING',
            'mode': 'NULLABLE',
            'description': 'Original uploaded file name',
        },
    ]

    def create_dataset(self, dataset_id: str) -> bool:
        """Create a BigQuery dataset."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Creating dataset {dataset_id} in {self.project_id}")
            return True

        try:
            from google.cloud import bigquery
            dataset = bigquery.Dataset(f"{self.project_id}.{dataset_id}")
            dataset.location = "US"
            
            self.client.create_dataset(dataset, timeout=30)
            logger.info(f"Created dataset {dataset_id}")
            return True
        except Exception as e:
            logger.error(f"Error creating dataset {dataset_id}: {e}")
            return False

    def create_table(self, dataset_id: str, table_id: str, schema: List[Dict]) -> bool:
        """Create a BigQuery table with schema plus auto-injected upload metadata columns."""
        # Append metadata columns to every table — enables row-level file upload deletion
        full_schema = list(schema) + self.METADATA_COLUMNS

        if not self.use_gcp or not self.client:
            logger.info(
                f"[MOCK] Creating table {dataset_id}.{table_id} with "
                f"{len(schema)} user columns + {len(self.METADATA_COLUMNS)} metadata columns"
            )
            return True

        try:
            from google.cloud import bigquery
            
            bq_schema = []
            for field in full_schema:
                bq_schema.append(
                    bigquery.SchemaField(
                        name=field['name'],
                        field_type=field.get('type', 'STRING'),
                        mode=field.get('mode', 'NULLABLE'),
                        description=field.get('description', '')
                    )
                )
            
            table_id_full = f"{self.project_id}.{dataset_id}.{table_id}"
            table = bigquery.Table(table_id_full, schema=bq_schema)
            
            self.client.create_table(table)
            logger.info(f"Created table {table_id_full} with metadata columns")
            return True
        except Exception as e:
            logger.error(f"Error creating table {dataset_id}.{table_id}: {e}")
            return False

    def load_from_gcs(
        self,
        dataset_id: str,
        table_id: str,
        gcs_uri: str,
        upload_id: Optional[str] = None,
        file_name: Optional[str] = None,
    ) -> Optional[str]:
        """Append rows from a GCS CSV into an existing BigQuery table.

        The CSV must already contain the metadata columns (_upload_id,
        _uploaded_at, _file_name) at the end of every row — injected by
        ``inject_metadata_into_csv()`` before the file was uploaded to GCS.

        Uses WRITE_APPEND so the table is never recreated; every upload
        adds rows to the same table.
        """
        if not self.use_gcp or not self.client:
            logger.info(
                f"[MOCK] Appending {gcs_uri} into {dataset_id}.{table_id} "
                f"(upload_id={upload_id})"
            )
            return "MOCK_JOB_ID"

        try:
            from google.cloud import bigquery

            table_id_full = f"{self.project_id}.{dataset_id}.{table_id}"
            job_config = bigquery.LoadJobConfig(
                source_format=bigquery.SourceFormat.CSV,
                skip_leading_rows=1,        # skip the header row in the CSV
                autodetect=False,           # use the existing table schema
                write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
                max_bad_records=0,
            )

            load_job = self.client.load_table_from_uri(
                gcs_uri, table_id_full, job_config=job_config
            )
            load_job.result()  # blocks until complete

            self.last_output_rows = load_job.output_rows or 0
            logger.info(
                f"Appended {self.last_output_rows} rows into {table_id_full} "
                f"(upload_id={upload_id})"
            )
            return load_job.job_id
        except Exception as e:
            logger.error(f"Error loading data into {dataset_id}.{table_id}: {e}")
            return None

    # ──────────────────────────────────────────────────────────────────────────
    # Deletion methods
    # ──────────────────────────────────────────────────────────────────────────

    def delete_rows_by_upload_id(self, dataset_id: str, table_id: str, upload_id: str) -> bool:
        """Delete all rows in a table that belong to a specific upload."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Deleting rows with _upload_id='{upload_id}' from {dataset_id}.{table_id}")
            return True

        try:
            safe_upload_id = upload_id.replace("'", "")
            dml = (
                f"DELETE FROM `{self.project_id}.{dataset_id}.{table_id}` "
                f"WHERE _upload_id = '{safe_upload_id}'"
            )
            job = self.client.query(dml)
            job.result()
            logger.info(f"Deleted rows with _upload_id='{upload_id}' from {dataset_id}.{table_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting rows by upload_id from {dataset_id}.{table_id}: {e}")
            return False

    def delete_table(self, dataset_id: str, table_id: str) -> bool:
        """Delete a BigQuery table."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Deleting table {dataset_id}.{table_id}")
            return True

        try:
            table_ref = f"{self.project_id}.{dataset_id}.{table_id}"
            self.client.delete_table(table_ref, not_found_ok=True)
            logger.info(f"Deleted table {table_ref}")
            return True
        except Exception as e:
            logger.error(f"Error deleting table {dataset_id}.{table_id}: {e}")
            return False

    def delete_dataset(self, dataset_id: str) -> bool:
        """Delete a BigQuery dataset and all its tables."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Deleting dataset {dataset_id} from {self.project_id}")
            return True

        try:
            dataset_ref = f"{self.project_id}.{dataset_id}"
            self.client.delete_dataset(dataset_ref, delete_contents=True, not_found_ok=True)
            logger.info(f"Deleted dataset {dataset_ref} (including all tables)")
            return True
        except Exception as e:
            logger.error(f"Error deleting dataset {dataset_id}: {e}")
            return False


class CloudStorageManager:
    """Manages Cloud Storage operations across multiple GCP projects."""
    
    def __init__(self, project_id: str):
        self.project_id = project_id
        self.use_gcp = os.getenv('USE_GCP', 'False') == 'True'
        
        if self.use_gcp:
            try:
                from google.cloud import storage
                self.client = storage.Client(project=project_id)
            except Exception as e:
                logger.error(f"Failed to initialize Storage client: {e}")
                self.client = None
        else:
            self.client = None

    def create_bucket(self, bucket_name: str) -> bool:
        """Create a Cloud Storage bucket."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Creating bucket {bucket_name}")
            return True

        try:
            bucket = self.client.bucket(bucket_name)
            bucket.location = "US"
            self.client.create_bucket(bucket)
            logger.info(f"Created bucket {bucket_name}")
            return True
        except Exception as e:
            logger.error(f"Error creating bucket {bucket_name}: {e}")
            return False

    def upload_file(self, bucket_name: str, gcs_path: str, local_file_path: str) -> bool:
        """Upload a file to Cloud Storage."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Uploading {local_file_path} to {bucket_name}/{gcs_path}")
            return True

        try:
            bucket = self.client.bucket(bucket_name)
            blob = bucket.blob(gcs_path)
            blob.upload_from_filename(local_file_path)
            logger.info(f"Uploaded file to {bucket_name}/{gcs_path}")
            return True
        except Exception as e:
            logger.error(f"Error uploading file to {bucket_name}/{gcs_path}: {e}")
            return False

    def download_file(self, bucket_name: str, gcs_path: str, local_file_path: str) -> bool:
        """Download a file from Cloud Storage."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Downloading {bucket_name}/{gcs_path} to {local_file_path}")
            return True

        try:
            bucket = self.client.bucket(bucket_name)
            blob = bucket.blob(gcs_path)
            blob.download_to_filename(local_file_path)
            logger.info(f"Downloaded file from {bucket_name}/{gcs_path}")
            return True
        except Exception as e:
            logger.error(f"Error downloading file from {bucket_name}/{gcs_path}: {e}")
            return False

    # ──────────────────────────────────────────────────────────────────────────
    # Deletion methods
    # ──────────────────────────────────────────────────────────────────────────

    def delete_file(self, bucket_name: str, gcs_path: str) -> bool:
        """Delete a single file (blob) from a GCS bucket."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Deleting GCS file {bucket_name}/{gcs_path}")
            return True

        try:
            bucket = self.client.bucket(bucket_name)
            blob = bucket.blob(gcs_path)
            blob.delete()
            logger.info(f"Deleted GCS file {bucket_name}/{gcs_path}")
            return True
        except Exception as e:
            logger.error(f"Error deleting GCS file {bucket_name}/{gcs_path}: {e}")
            return False

    def delete_folder(self, bucket_name: str, folder_prefix: str) -> bool:
        """Delete all blobs under a folder prefix in a GCS bucket."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Deleting GCS folder {bucket_name}/{folder_prefix}")
            return True

        try:
            bucket = self.client.bucket(bucket_name)
            blobs = list(self.client.list_blobs(bucket_name, prefix=folder_prefix))
            if blobs:
                bucket.delete_blobs(blobs)
                logger.info(f"Deleted {len(blobs)} blobs under {bucket_name}/{folder_prefix}")
            else:
                logger.info(f"No blobs found under {bucket_name}/{folder_prefix}")
            return True
        except Exception as e:
            logger.error(f"Error deleting GCS folder {bucket_name}/{folder_prefix}: {e}")
            return False

    def delete_bucket(self, bucket_name: str) -> bool:
        """Delete an entire GCS bucket (including all its contents)."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Deleting GCS bucket {bucket_name}")
            return True

        try:
            bucket = self.client.get_bucket(bucket_name)
            # Delete all objects first
            blobs = list(self.client.list_blobs(bucket_name))
            if blobs:
                bucket.delete_blobs(blobs)
            bucket.delete()
            logger.info(f"Deleted GCS bucket {bucket_name}")
            return True
        except Exception as e:
            logger.error(f"Error deleting GCS bucket {bucket_name}: {e}")
            return False


class CloudTasksManager:
    """Manages Cloud Tasks for async background jobs."""
    
    def __init__(self, project_id: str):
        self.project_id = project_id
        self.use_gcp = os.getenv('USE_GCP', 'False') == 'True'
        
        if self.use_gcp:
            try:
                from google.cloud import tasks_v2
                self.client = tasks_v2.CloudTasksClient()
            except Exception as e:
                logger.error(f"Failed to initialize Cloud Tasks client: {e}")
                self.client = None
        else:
            self.client = None

    def create_task(self, queue_name: str, location: str, payload: Dict) -> Optional[str]:
        """Create a Cloud Task for processing file uploads."""
        if not self.use_gcp or not self.client:
            logger.info(f"[MOCK] Creating task in queue {queue_name} with payload {payload}")
            return f"MOCK_TASK_{datetime.now().timestamp()}"

        try:
            from google.cloud import tasks_v2
            from google.protobuf import timestamp_pb2
            import json
            
            parent = self.client.queue_path(self.project_id, location, queue_name)
            
            task = {
                'http_request': {
                    'http_method': tasks_v2.HttpMethod.POST,
                    'url': os.getenv('TASK_HANDLER_URL', 'http://localhost:8000/api/process-upload/'),
                    'headers': {'Content-Type': 'application/json'},
                    'body': json.dumps(payload).encode(),
                }
            }
            
            response = self.client.create_task(request={'parent': parent, 'task': task})
            logger.info(f"Created task {response.name}")
            return response.name
        except Exception as e:
            logger.error(f"Error creating task: {e}")
            return None
