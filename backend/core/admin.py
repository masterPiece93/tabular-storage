"""
Django admin configuration.
"""

from django.contrib import admin
from core.models import GCPProject, Account, DataSource, FileUpload, CloudTaskJob


@admin.register(GCPProject)
class GCPProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'gcp_project_id', 'is_active', 'created_at')
    search_fields = ('name', 'gcp_project_id')
    list_filter = ('is_active', 'created_at')


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('name', 'project', 'bq_dataset_name', 'gcs_bucket_name', 'is_active', 'created_at')
    search_fields = ('name', 'project__name', 'bq_dataset_name', 'gcs_bucket_name')
    list_filter = ('project', 'is_active', 'created_at')
    readonly_fields = ('bq_dataset_name', 'gcs_bucket_name', 'created_at', 'updated_at')


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'account', 'bq_table_name', 'schema_version', 'is_active', 'created_at')
    search_fields = ('name', 'account__name', 'bq_table_name', 'gcs_folder_path')
    list_filter = ('account', 'is_active', 'schema_version', 'created_at')
    readonly_fields = ('bq_table_name', 'gcs_folder_path', 'created_at', 'updated_at')


@admin.register(FileUpload)
class FileUploadAdmin(admin.ModelAdmin):
    list_display = ('file_name', 'datasource', 'status', 'rows_uploaded', 'uploaded_at')
    search_fields = ('file_name', 'datasource__name', 'gcs_path')
    list_filter = ('status', 'datasource', 'uploaded_at')
    readonly_fields = ('gcs_path', 'uploaded_at', 'completed_at')


@admin.register(CloudTaskJob)
class CloudTaskJobAdmin(admin.ModelAdmin):
    list_display = ('file_upload', 'status', 'created_at', 'completed_at')
    search_fields = ('cloud_task_name', 'file_upload__file_name')
    list_filter = ('status', 'created_at')
    readonly_fields = ('created_at', 'started_at', 'completed_at')
