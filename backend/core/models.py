"""
Django models for the core app.
Defines the 3-level hierarchy: Project > Account > DataSource
"""

from django.db import models
from django.contrib.auth.models import User
import uuid
import json


class GCPProject(models.Model):
    """
    Represents a GCP Project.
    Each GCP Project is a logical container for accounts.
    """
    name = models.CharField(max_length=255, unique=True)
    gcp_project_id = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'gcp_project'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.gcp_project_id})"


class Account(models.Model):
    """
    Represents an Account within a GCP Project.
    Each Account has:
    - A BigQuery Dataset
    - A Cloud Storage Bucket
    """
    project = models.ForeignKey(GCPProject, on_delete=models.CASCADE, related_name='accounts')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    
    # GCP Resources naming convention: account_<account_id>
    bq_dataset_name = models.CharField(max_length=1024, unique=True)
    gcs_bucket_name = models.CharField(max_length=1024, unique=True)
    
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'account'
        ordering = ['-created_at']
        unique_together = ('project', 'name')

    def __str__(self):
        return f"{self.project.name}/{self.name}"


class DataSource(models.Model):
    """
    Represents a DataSource within an Account.
    Each DataSource has:
    - A BigQuery Table
    - A Cloud Storage Folder
    - A Schema Definition
    """
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='datasources')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    
    # GCP Resources naming convention: table_<datasource_id>
    bq_table_name = models.CharField(max_length=1024, unique=True)
    gcs_folder_path = models.CharField(max_length=2048, unique=True)
    
    # Schema stored as JSON
    schema = models.JSONField(default=dict, help_text="Column definitions and validation rules")
    schema_version = models.IntegerField(default=1)
    
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'data_source'
        ordering = ['-created_at']
        unique_together = ('account', 'name')

    def __str__(self):
        return f"{self.account.project.name}/{self.account.name}/{self.name}"


class FileUpload(models.Model):
    """
    Tracks file uploads to a DataSource.
    Monitors the lifecycle of a file through Cloud Storage and BigQuery.
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending Upload'),
        ('UPLOADED_TO_GCS', 'Uploaded to Cloud Storage'),
        ('PROCESSING', 'Processing in BigQuery'),
        ('COMPLETED', 'Completed in BigQuery'),
        ('FAILED', 'Failed'),
    ]
    
    datasource = models.ForeignKey(DataSource, on_delete=models.CASCADE, related_name='uploads')
    file_name = models.CharField(max_length=1024)
    file_size = models.BigIntegerField()
    
    # Unique identifier for this upload — used to tag rows in BigQuery for targeted deletion
    upload_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    
    # GCS file path
    gcs_path = models.CharField(max_length=2048, unique=True)
    
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='PENDING')
    
    # Tracking BigQuery load job
    bq_load_job_id = models.CharField(max_length=255, blank=True, null=True)
    
    # Row counts
    rows_uploaded = models.BigIntegerField(default=0)
    rows_failed = models.BigIntegerField(default=0)
    
    error_message = models.TextField(blank=True, null=True)
    
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'file_upload'
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.datasource.name}/{self.file_name} - {self.status}"


class CloudTaskJob(models.Model):
    """
    Tracks Cloud Tasks jobs for async processing.
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('RUNNING', 'Running'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    
    file_upload = models.OneToOneField(FileUpload, on_delete=models.CASCADE, related_name='task_job')
    cloud_task_name = models.CharField(max_length=2048)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='PENDING')
    
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'cloud_task_job'
        ordering = ['-created_at']

    def __str__(self):
        return f"Task for {self.file_upload.file_name} - {self.status}"
