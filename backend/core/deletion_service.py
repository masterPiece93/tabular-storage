"""
Atomic deletion service for FileUpload, DataSource, and Account.

Deletion cascade:
  Account  → DataSources → FileUploads
               ↓                ↓
        BQ table + GCS      BQ rows + GCS file
        folder deleted       deleted by upload_id

Design notes
------------
- All DB changes are wrapped in ``django.db.transaction.atomic``.
- GCP cloud resource deletion happens AFTER the DB transaction commits
  (GCP calls are not transactional, but we prefer leaving orphaned cloud
  resources over losing DB references for debugging).
- Every GCP error is logged and re-raised so callers can surface it to
  the user.  Partial failures produce clear log messages.
- USE_GCP=False → mock mode: GCP steps are skipped, only DB is cleaned up.
"""

import logging
import os

from django.db import transaction

from core.models import Account, DataSource, FileUpload
from core.gcp_manager import BigQueryManager, CloudStorageManager

logger = logging.getLogger(__name__)

USE_GCP = os.getenv('USE_GCP', 'False') == 'True'


# ──────────────────────────────────────────────────────────────────────────────
# File-upload deletion
# ──────────────────────────────────────────────────────────────────────────────

def delete_file_upload(file_upload_id: int) -> None:
    """
    Atomically delete a single file upload.

    Steps:
    1. Load the record (raise 404-style if missing).
    2. Inside a DB transaction, mark it as deleted / delete the DB row.
    3. After commit: delete the GCS file and purge BQ rows tagged with
       the upload's ``upload_id``.

    Raises:
        FileUpload.DoesNotExist  – if the record is not found.
        Exception                – if a GCP operation fails.
    """
    file_upload = FileUpload.objects.select_related(
        'datasource__account__project'
    ).get(id=file_upload_id)

    datasource = file_upload.datasource
    account = datasource.account
    project = account.project

    upload_id_str = str(file_upload.upload_id)
    gcs_path = file_upload.gcs_path
    file_name = file_upload.file_name

    logger.info(
        f"[DELETE FILE] Starting deletion of FileUpload id={file_upload_id} "
        f"upload_id={upload_id_str} file={file_name}"
    )

    # ── 1. DB deletion (atomic) ──
    with transaction.atomic():
        # Delete associated CloudTaskJob (OneToOne, cascade would handle it
        # but we log it explicitly)
        if hasattr(file_upload, 'task_job'):
            file_upload.task_job.delete()
        file_upload.delete()
        logger.info(f"[DELETE FILE] DB record deleted for FileUpload id={file_upload_id}")

    # ── 2. GCP cleanup (after DB commit) ──
    if USE_GCP:
        _delete_file_gcp(
            project_id=project.gcp_project_id,
            bucket_name=account.gcs_bucket_name,
            gcs_path=gcs_path,
            dataset_id=account.bq_dataset_name,
            table_id=datasource.bq_table_name,
            upload_id=upload_id_str,
        )
    else:
        logger.info(f"[DELETE FILE] GCP skipped (USE_GCP=False) for upload_id={upload_id_str}")

    logger.info(f"[DELETE FILE] Completed deletion of FileUpload id={file_upload_id}")


def _delete_file_gcp(
    project_id: str,
    bucket_name: str,
    gcs_path: str,
    dataset_id: str,
    table_id: str,
    upload_id: str,
) -> None:
    """Internal: perform GCP cloud-resource deletion for a single file upload."""
    errors = []

    # Delete the GCS blob
    try:
        gcs = CloudStorageManager(project_id)
        gcs.delete_file(bucket_name, gcs_path)
        logger.info(f"[DELETE FILE] GCS file deleted: {bucket_name}/{gcs_path}")
    except Exception as exc:
        msg = f"GCS file deletion failed ({bucket_name}/{gcs_path}): {exc}"
        logger.error(f"[DELETE FILE] {msg}")
        errors.append(msg)

    # Delete BQ rows tagged with this upload_id
    try:
        bq = BigQueryManager(project_id)
        bq.delete_rows_by_upload_id(dataset_id, table_id, upload_id)
        logger.info(
            f"[DELETE FILE] BQ rows deleted for upload_id={upload_id} "
            f"from {dataset_id}.{table_id}"
        )
    except Exception as exc:
        msg = f"BQ row deletion failed (upload_id={upload_id}): {exc}"
        logger.error(f"[DELETE FILE] {msg}")
        errors.append(msg)

    if errors:
        raise RuntimeError(
            f"File upload deleted from DB but GCP cleanup had errors: {'; '.join(errors)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# DataSource deletion
# ──────────────────────────────────────────────────────────────────────────────

def delete_datasource(datasource_id: int) -> None:
    """
    Atomically delete a DataSource and all its FileUploads.

    Steps:
    1. Load the record with all related file uploads.
    2. Collect GCP-relevant info BEFORE the DB transaction.
    3. Inside a DB transaction, delete all FileUploads then the DataSource.
    4. After commit: for each upload, delete GCS file + BQ rows; then
       drop the BQ table and delete the GCS folder.

    Raises:
        DataSource.DoesNotExist – if the record is not found.
        Exception               – if a GCP operation fails.
    """
    datasource = DataSource.objects.select_related(
        'account__project'
    ).prefetch_related('uploads').get(id=datasource_id)

    account = datasource.account
    project = account.project

    # Snapshot upload info before DB deletion
    uploads_snapshot = [
        {
            'upload_id': str(u.upload_id),
            'gcs_path': u.gcs_path,
            'file_name': u.file_name,
        }
        for u in datasource.uploads.all()
    ]

    logger.info(
        f"[DELETE DS] Starting deletion of DataSource id={datasource_id} "
        f"name={datasource.name} ({len(uploads_snapshot)} uploads)"
    )

    # ── 1. DB deletion (atomic) ──
    with transaction.atomic():
        # CASCADE on FileUpload.datasource handles child rows, but we
        # iterate explicitly for clear logging
        for upload in datasource.uploads.all():
            if hasattr(upload, 'task_job'):
                upload.task_job.delete()
            upload.delete()
        datasource.delete()
        logger.info(
            f"[DELETE DS] DB records deleted for DataSource id={datasource_id} "
            f"and {len(uploads_snapshot)} file upload(s)"
        )

    # ── 2. GCP cleanup (after DB commit) ──
    if USE_GCP:
        _delete_datasource_gcp(
            project_id=project.gcp_project_id,
            bucket_name=account.gcs_bucket_name,
            gcs_folder_path=datasource.gcs_folder_path,
            dataset_id=account.bq_dataset_name,
            table_id=datasource.bq_table_name,
            uploads_snapshot=uploads_snapshot,
        )
    else:
        logger.info(f"[DELETE DS] GCP skipped (USE_GCP=False) for datasource id={datasource_id}")

    logger.info(f"[DELETE DS] Completed deletion of DataSource id={datasource_id}")


def _delete_datasource_gcp(
    project_id: str,
    bucket_name: str,
    gcs_folder_path: str,
    dataset_id: str,
    table_id: str,
    uploads_snapshot: list,
) -> None:
    """Internal: perform GCP cleanup for a datasource (table + folder)."""
    errors = []

    bq = BigQueryManager(project_id)
    gcs = CloudStorageManager(project_id)

    # Drop the BQ table (contains all rows from all uploads)
    try:
        bq.delete_table(dataset_id, table_id)
        logger.info(f"[DELETE DS] BQ table dropped: {dataset_id}.{table_id}")
    except Exception as exc:
        msg = f"BQ table deletion failed ({dataset_id}.{table_id}): {exc}"
        logger.error(f"[DELETE DS] {msg}")
        errors.append(msg)

    # Delete the entire GCS folder for this datasource
    try:
        gcs.delete_folder(bucket_name, gcs_folder_path)
        logger.info(f"[DELETE DS] GCS folder deleted: {bucket_name}/{gcs_folder_path}")
    except Exception as exc:
        msg = f"GCS folder deletion failed ({bucket_name}/{gcs_folder_path}): {exc}"
        logger.error(f"[DELETE DS] {msg}")
        errors.append(msg)

    if errors:
        raise RuntimeError(
            f"DataSource deleted from DB but GCP cleanup had errors: {'; '.join(errors)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# Account deletion
# ──────────────────────────────────────────────────────────────────────────────

def delete_account(account_id: int) -> None:
    """
    Atomically delete an Account, all its DataSources, and all FileUploads.

    Steps:
    1. Load the account with all related data.
    2. Snapshot GCP-relevant info BEFORE the DB transaction.
    3. Inside a DB transaction, delete everything bottom-up
       (FileUploads → CloudTaskJobs → DataSources → Account).
    4. After commit: for each datasource, drop its BQ table and GCS folder;
       finally delete the BQ dataset and the GCS bucket.

    Raises:
        Account.DoesNotExist – if the record is not found.
        Exception            – if a GCP operation fails.
    """
    account = Account.objects.select_related('project').prefetch_related(
        'datasources__uploads'
    ).get(id=account_id)

    project = account.project

    # Snapshot datasource info before DB deletion
    datasources_snapshot = []
    for ds in account.datasources.all():
        uploads_snap = [
            {
                'upload_id': str(u.upload_id),
                'gcs_path': u.gcs_path,
                'file_name': u.file_name,
            }
            for u in ds.uploads.all()
        ]
        datasources_snapshot.append(
            {
                'datasource_id': ds.id,
                'bq_table_name': ds.bq_table_name,
                'gcs_folder_path': ds.gcs_folder_path,
                'uploads': uploads_snap,
            }
        )

    total_files = sum(len(d['uploads']) for d in datasources_snapshot)
    logger.info(
        f"[DELETE ACCOUNT] Starting deletion of Account id={account_id} "
        f"name={account.name} "
        f"({len(datasources_snapshot)} datasource(s), {total_files} file(s))"
    )

    # ── 1. DB deletion (atomic) ──
    with transaction.atomic():
        for ds in account.datasources.all():
            for upload in ds.uploads.all():
                if hasattr(upload, 'task_job'):
                    upload.task_job.delete()
                upload.delete()
            ds.delete()
        account.delete()
        logger.info(
            f"[DELETE ACCOUNT] DB records deleted for Account id={account_id}, "
            f"{len(datasources_snapshot)} datasource(s), {total_files} file(s)"
        )

    # ── 2. GCP cleanup (after DB commit) ──
    if USE_GCP:
        _delete_account_gcp(
            project_id=project.gcp_project_id,
            bucket_name=account.gcs_bucket_name,
            dataset_id=account.bq_dataset_name,
            datasources_snapshot=datasources_snapshot,
        )
    else:
        logger.info(f"[DELETE ACCOUNT] GCP skipped (USE_GCP=False) for account id={account_id}")

    logger.info(f"[DELETE ACCOUNT] Completed deletion of Account id={account_id}")


def _delete_account_gcp(
    project_id: str,
    bucket_name: str,
    dataset_id: str,
    datasources_snapshot: list,
) -> None:
    """Internal: perform GCP cleanup for an account (dataset + bucket)."""
    errors = []

    bq = BigQueryManager(project_id)
    gcs = CloudStorageManager(project_id)

    # Drop the entire BQ dataset (deletes all tables inside it)
    try:
        bq.delete_dataset(dataset_id)
        logger.info(f"[DELETE ACCOUNT] BQ dataset deleted: {dataset_id}")
    except Exception as exc:
        msg = f"BQ dataset deletion failed ({dataset_id}): {exc}"
        logger.error(f"[DELETE ACCOUNT] {msg}")
        errors.append(msg)

    # Delete the GCS bucket (deletes all files inside it)
    try:
        gcs.delete_bucket(bucket_name)
        logger.info(f"[DELETE ACCOUNT] GCS bucket deleted: {bucket_name}")
    except Exception as exc:
        msg = f"GCS bucket deletion failed ({bucket_name}): {exc}"
        logger.error(f"[DELETE ACCOUNT] {msg}")
        errors.append(msg)

    if errors:
        raise RuntimeError(
            f"Account deleted from DB but GCP cleanup had errors: {'; '.join(errors)}"
        )
