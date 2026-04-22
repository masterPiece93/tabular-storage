"""
Serializers for API endpoints.
"""

from rest_framework import serializers
from core.models import GCPProject, Account, DataSource, FileUpload, CloudTaskJob


class GCPProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = GCPProject
        fields = ['id', 'name', 'gcp_project_id', 'description', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class AccountSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source='project.name', read_only=True)
    
    class Meta:
        model = Account
        fields = ['id', 'project', 'project_name', 'name', 'description', 
                  'bq_dataset_name', 'gcs_bucket_name', 'is_active', 'created_at']
        read_only_fields = ['id', 'bq_dataset_name', 'gcs_bucket_name', 'created_at']


class DataSourceSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source='account.name', read_only=True)
    project_name = serializers.CharField(source='account.project.name', read_only=True)
    
    class Meta:
        model = DataSource
        fields = ['id', 'account', 'account_name', 'project_name', 'name', 'description',
                  'bq_table_name', 'gcs_folder_path', 'schema', 'schema_version', 'is_active', 'created_at']
        read_only_fields = ['id', 'bq_table_name', 'gcs_folder_path', 'created_at']


class FileUploadSerializer(serializers.ModelSerializer):
    datasource_name = serializers.CharField(source='datasource.name', read_only=True)
    
    class Meta:
        model = FileUpload
        fields = ['id', 'upload_id', 'datasource', 'datasource_name', 'file_name', 'file_size',
                  'gcs_path', 'status', 'rows_uploaded', 'rows_failed', 
                  'error_message', 'uploaded_at', 'completed_at']
        read_only_fields = ['id', 'upload_id', 'gcs_path', 'rows_uploaded', 'rows_failed', 
                            'error_message', 'uploaded_at', 'completed_at']


class CloudTaskJobSerializer(serializers.ModelSerializer):
    file_upload = FileUploadSerializer(read_only=True)
    
    class Meta:
        model = CloudTaskJob
        fields = ['id', 'file_upload', 'cloud_task_name', 'status', 
                  'created_at', 'started_at', 'completed_at']
        read_only_fields = ['id', 'cloud_task_name', 'created_at', 'started_at', 'completed_at']
