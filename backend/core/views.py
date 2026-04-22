"""
API Views for data storage application.
"""

import os
import logging
from datetime import datetime
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from core.models import GCPProject, Account, DataSource, FileUpload, CloudTaskJob
from core.serializers import (
    GCPProjectSerializer, AccountSerializer, DataSourceSerializer,
    FileUploadSerializer, CloudTaskJobSerializer
)
from core.gcp_manager import BigQueryManager, CloudStorageManager, CloudTasksManager, inject_metadata_into_csv
from core import deletion_service

logger = logging.getLogger(__name__)

# BigQuery supported data types
BIGQUERY_DATATYPES = [
    {
        'name': 'STRING',
        'description': 'Variable length character data',
        'examples': ['text', 'names', 'addresses']
    },
    {
        'name': 'INTEGER',
        'description': 'Whole numbers (-9,223,372,036,854,775,808 to 9,223,372,036,854,775,807)',
        'examples': ['counts', 'ages', 'IDs']
    },
    {
        'name': 'FLOAT64',
        'description': 'Floating point numbers with ~15 decimal digits of precision',
        'examples': ['prices', 'measurements', 'percentages']
    },
    {
        'name': 'NUMERIC',
        'description': 'Fixed-point decimal numbers (up to 38 digits)',
        'examples': ['money', 'precise decimals']
    },
    {
        'name': 'BOOLEAN',
        'description': 'True or False',
        'examples': ['flags', 'active status']
    },
    {
        'name': 'DATE',
        'description': 'Date in YYYY-MM-DD format',
        'examples': ['birth dates', 'transaction dates']
    },
    {
        'name': 'TIME',
        'description': 'Time in HH:MM:SS format',
        'examples': ['event times', 'durations']
    },
    {
        'name': 'DATETIME',
        'description': 'Date and time in YYYY-MM-DD HH:MM:SS format',
        'examples': ['timestamps', 'created_at']
    },
    {
        'name': 'TIMESTAMP',
        'description': 'Microsecond-precision timestamp',
        'examples': ['event timestamps', 'UTC times']
    },
    {
        'name': 'BYTES',
        'description': 'Binary data',
        'examples': ['encoded data', 'binary files']
    },
    {
        'name': 'ARRAY',
        'description': 'Array of values of a specific type',
        'examples': ['lists', 'repeated fields']
    },
    {
        'name': 'STRUCT',
        'description': 'Nested records with multiple fields',
        'examples': ['complex objects', 'nested data']
    },
    {
        'name': 'GEOGRAPHY',
        'description': 'Geographic location (latitude/longitude)',
        'examples': ['locations', 'coordinates']
    },
    {
        'name': 'JSON',
        'description': 'JSON-formatted string data',
        'examples': ['JSON objects', 'serialized data']
    }
]

COLUMN_MODES = [
    {
        'name': 'NULLABLE',
        'description': 'Field can contain NULL values (default)',
        'default': True
    },
    {
        'name': 'REQUIRED',
        'description': 'Field must contain a value',
        'default': False
    },
    {
        'name': 'REPEATED',
        'description': 'Field contains an array of values',
        'default': False
    }
]


@api_view(['GET'])
def get_bigquery_datatypes(request):
    """Get list of supported BigQuery data types."""
    return Response({
        'datatypes': BIGQUERY_DATATYPES,
        'modes': COLUMN_MODES
    })


class GCPProjectViewSet(viewsets.ModelViewSet):
    """ViewSet for managing GCP Projects."""
    queryset = GCPProject.objects.all()
    serializer_class = GCPProjectSerializer
    
    def perform_create(self, serializer):
        # Only set created_by if user is authenticated
        if self.request.user and self.request.user.is_authenticated:
            serializer.save(created_by=self.request.user)
        else:
            serializer.save(created_by=None)


class AccountViewSet(viewsets.ModelViewSet):
    """ViewSet for managing Accounts."""
    serializer_class = AccountSerializer
    
    def get_queryset(self):
        # Accept both 'project_id' and 'project' parameter names for compatibility
        project_id = self.request.query_params.get('project_id') or self.request.query_params.get('project')
        if project_id:
            return Account.objects.filter(project_id=project_id)
        return Account.objects.all()
    
    def perform_create(self, serializer):
        logger.info('=' * 80)
        logger.info('ACCOUNT CREATION INITIATED')
        logger.info('=' * 80)
        
        # Only set created_by if user is authenticated
        user = self.request.user if self.request.user and self.request.user.is_authenticated else None
        logger.info(f"Created by user: {user}")
        
        account = serializer.save(created_by=user)
        logger.info(f"Account created in DB: ID={account.id}, Name={account.name}, Project={account.project.name}")
        
        # Generate naming convention compliant names
        account.bq_dataset_name = f"account_{account.id}_{account.name.lower().replace(' ', '_')}"
        account.gcs_bucket_name = f"account-{account.id}-{account.name.lower().replace(' ', '-')}"
        account.save()
        logger.info(f"Generated naming convention:")
        logger.info(f"  - BigQuery Dataset: {account.bq_dataset_name}")
        logger.info(f"  - GCS Bucket: {account.gcs_bucket_name}")
        
        # Create GCP resources if enabled
        use_gcp = os.getenv('USE_GCP') == 'True'
        logger.info(f"USE_GCP environment variable: {use_gcp}")
        
        if use_gcp:
            logger.info('Initiating GCP resource creation...')
            try:
                logger.info(f"GCP Project ID: {account.project.gcp_project_id}")
                
                # Create BigQuery Dataset
                logger.info(f"Creating BigQuery dataset: {account.bq_dataset_name}")
                bq_manager = BigQueryManager(account.project.gcp_project_id)
                logger.info("BigQueryManager initialized successfully")
                
                bq_result = bq_manager.create_dataset(account.bq_dataset_name)
                logger.info(f"✓ BigQuery dataset created successfully: {bq_result}")
                
                # Create GCS Bucket
                logger.info(f"Creating GCS bucket: {account.gcs_bucket_name}")
                gcs_manager = CloudStorageManager(account.project.gcp_project_id)
                logger.info("CloudStorageManager initialized successfully")
                
                gcs_result = gcs_manager.create_bucket(account.gcs_bucket_name)
                logger.info(f"✓ GCS bucket created successfully: {gcs_result}")
                
                logger.info('=' * 80)
                logger.info(f'✓ ACCOUNT CREATION COMPLETED SUCCESSFULLY - Account ID: {account.id}')
                logger.info('=' * 80)
                
            except Exception as e:
                logger.error('=' * 80)
                logger.error(f'✗ GCP RESOURCE CREATION FAILED for Account ID: {account.id}')
                logger.error(f'Error Type: {type(e).__name__}')
                logger.error(f'Error Message: {str(e)}')
                logger.error('=' * 80, exc_info=True)
                raise
        else:
            logger.info('GCP integration disabled (USE_GCP=False) - skipping GCP resource creation')
            logger.info('=' * 80)
            logger.info(f'ACCOUNT CREATED (without GCP resources) - Account ID: {account.id}')
            logger.info('=' * 80)

    def destroy(self, request, *args, **kwargs):
        """Delete account + all datasources/files from DB and GCP (atomic)."""
        account = self.get_object()
        logger.info(f"[DELETE ACCOUNT] Received delete request for Account id={account.id}")
        try:
            deletion_service.delete_account(account.id)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Account.DoesNotExist:
            return Response({'error': 'Account not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as exc:
            logger.error(f"[DELETE ACCOUNT] Failed: {exc}", exc_info=True)
            return Response(
                {'error': str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class DataSourceViewSet(viewsets.ModelViewSet):
    """ViewSet for managing DataSources."""
    serializer_class = DataSourceSerializer
    
    def get_queryset(self):
        # Accept both 'account_id' and 'account' parameter names for compatibility
        account_id = self.request.query_params.get('account_id') or self.request.query_params.get('account')
        if account_id:
            return DataSource.objects.filter(account_id=account_id)
        return DataSource.objects.all()
    
    def perform_create(self, serializer):
        logger.info('=' * 80)
        logger.info('DATASOURCE CREATION INITIATED')
        logger.info('=' * 80)
        
        # Only set created_by if user is authenticated
        user = self.request.user if self.request.user and self.request.user.is_authenticated else None
        logger.info(f"Created by user: {user}")
        
        datasource = serializer.save(created_by=user)
        logger.info(f"DataSource created in DB: ID={datasource.id}, Name={datasource.name}, Account={datasource.account.name}")
        
        # Generate naming convention compliant names
        datasource.bq_table_name = f"table_{datasource.id}_{datasource.name.lower().replace(' ', '_')}"
        datasource.gcs_folder_path = f"datasource/{datasource.id}/{datasource.name.lower().replace(' ', '_')}/"
        datasource.save()
        logger.info(f"Generated naming convention:")
        logger.info(f"  - BigQuery Table: {datasource.bq_table_name}")
        logger.info(f"  - GCS Folder Path: {datasource.gcs_folder_path}")
        
        # Create BigQuery table with schema
        use_gcp = os.getenv('USE_GCP') == 'True'
        logger.info(f"USE_GCP environment variable: {use_gcp}")
        
        if use_gcp and datasource.schema:
            logger.info('Initiating GCP table creation...')
            try:
                logger.info(f"GCP Project ID: {datasource.account.project.gcp_project_id}")
                logger.info(f"Target Dataset: {datasource.account.bq_dataset_name}")
                
                # Get schema columns
                schema_columns = datasource.schema.get('columns', [])
                logger.info(f"Schema contains {len(schema_columns)} columns:")
                for col in schema_columns:
                    logger.info(f"  - Column: {col.get('name')}, Type: {col.get('type')}, Mode: {col.get('mode', 'NULLABLE')}")
                
                # Create BigQuery table
                logger.info(f"Creating BigQuery table: {datasource.bq_table_name}")
                bq_manager = BigQueryManager(datasource.account.project.gcp_project_id)
                logger.info("BigQueryManager initialized successfully")
                
                table_result = bq_manager.create_table(
                    datasource.account.bq_dataset_name,
                    datasource.bq_table_name,
                    schema_columns
                )
                logger.info(f"✓ BigQuery table created successfully: {table_result}")
                
                logger.info('=' * 80)
                logger.info(f'✓ DATASOURCE CREATION COMPLETED SUCCESSFULLY - DataSource ID: {datasource.id}')
                logger.info('=' * 80)
                
            except Exception as e:
                logger.error('=' * 80)
                logger.error(f'✗ BIGQUERY TABLE CREATION FAILED for DataSource ID: {datasource.id}')
                logger.error(f'Error Type: {type(e).__name__}')
                logger.error(f'Error Message: {str(e)}')
                logger.error('=' * 80, exc_info=True)
                raise
        elif use_gcp and not datasource.schema:
            logger.warning('GCP enabled but no schema provided for DataSource')
            logger.info('BigQuery table creation skipped (no schema)')
            logger.info(f'DataSource created without BigQuery table - DataSource ID: {datasource.id}')
        else:
            logger.info('GCP integration disabled (USE_GCP=False) - skipping BigQuery table creation')
            logger.info(f'DataSource created without GCP resources - DataSource ID: {datasource.id}')
    
    def destroy(self, request, *args, **kwargs):
        """Delete datasource + all files from DB and GCP (atomic)."""
        datasource = self.get_object()
        logger.info(f"[DELETE DS] Received delete request for DataSource id={datasource.id}")
        try:
            deletion_service.delete_datasource(datasource.id)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except DataSource.DoesNotExist:
            return Response({'error': 'DataSource not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as exc:
            logger.error(f"[DELETE DS] Failed: {exc}", exc_info=True)
            return Response(
                {'error': str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
    
    @action(detail=True, methods=['post'])
    def update_schema(self, request, pk=None):
        """Update the schema for a DataSource."""
        datasource = self.get_object()
        schema = request.data.get('schema')
        
        if not schema:
            return Response(
                {'error': 'Schema is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        datasource.schema = schema
        datasource.schema_version += 1
        datasource.save()
        
        return Response(
            self.get_serializer(datasource).data,
            status=status.HTTP_200_OK
        )


class FileUploadViewSet(viewsets.ModelViewSet):
    """ViewSet for managing file uploads."""
    queryset = FileUpload.objects.all()
    serializer_class = FileUploadSerializer
    parser_classes = (MultiPartParser, FormParser)
    
    def get_queryset(self):
        datasource_id = self.request.query_params.get('datasource')
        if datasource_id:
            return FileUpload.objects.filter(datasource_id=datasource_id)
        return FileUpload.objects.all()

    def destroy(self, request, *args, **kwargs):
        """Delete file upload record from DB and purge its GCS file + BQ rows (atomic)."""
        file_upload = self.get_object()
        logger.info(f"[DELETE FILE] Received delete request for FileUpload id={file_upload.id}")
        try:
            deletion_service.delete_file_upload(file_upload.id)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except FileUpload.DoesNotExist:
            return Response({'error': 'FileUpload not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as exc:
            logger.error(f"[DELETE FILE] Failed: {exc}", exc_info=True)
            return Response(
                {'error': str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
    
    def create(self, request, *args, **kwargs):
        """Handle file upload to a DataSource - overridden to handle multipart data."""
        logger.info('=' * 80)
        logger.info('FILE UPLOAD INITIATED')
        logger.info('=' * 80)
        
        datasource_id = request.data.get('datasource')
        file_obj = request.FILES.get('file')
        
        logger.info(f"Upload Request - DataSource ID: {datasource_id}, File Name: {file_obj.name if file_obj else 'None'}")
        
        if not datasource_id or not file_obj:
            logger.error(f"✗ UPLOAD VALIDATION FAILED - Missing: datasource={datasource_id}, file={file_obj is not None}")
            return Response(
                {'error': 'datasource and file are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        datasource = get_object_or_404(DataSource, id=datasource_id)
        logger.info(f"DataSource found: ID={datasource.id}, Name={datasource.name}, Account={datasource.account.name}")
        logger.info(f"File Details - Name: {file_obj.name}, Size: {file_obj.size} bytes, Content-Type: {file_obj.content_type}")
        
        # Validate file type
        allowed_extensions = ['.csv', '.xls', '.xlsx']
        file_ext = os.path.splitext(file_obj.name)[1].lower()
        
        logger.info(f"File extension: {file_ext}")
        if file_ext not in allowed_extensions:
            logger.error(f"✗ FILE TYPE VALIDATION FAILED - Extension {file_ext} not in {allowed_extensions}")
            return Response(
                {'error': f'File type {file_ext} not allowed. Allowed: {allowed_extensions}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        logger.info(f"✓ File type validation passed")
        
        # Validate CSV against DataSource schema BEFORE uploading
        if datasource.schema:
            from core.csv_validator import CSVValidator
            
            logger.info(f"Schema validation required - {len(datasource.schema.get('columns', []))} columns expected")
            validator = CSVValidator(datasource.schema)
            is_valid, validation_errors = validator.validate_file(file_obj)
            
            if not is_valid:
                # Return validation errors to client
                logger.warning(f"✗ CSV VALIDATION FAILED for file '{file_obj.name}': {validation_errors}")
                return Response(
                    {
                        'error': 'CSV validation failed',
                        'details': validation_errors,
                        'schema': {
                            'columns': [
                                {
                                    'name': col['name'],
                                    'type': col['type'],
                                    'mode': col.get('mode', 'NULLABLE')
                                }
                                for col in datasource.schema.get('columns', [])
                            ]
                        }
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            logger.info(f"✓ CSV validation passed for file '{file_obj.name}'")
            
            # Reset file pointer after validation
            file_obj.seek(0)
        else:
            logger.info(f"No schema validation required for this datasource")
        
        # Create FileUpload record
        gcs_path = f"{datasource.gcs_folder_path}{datetime.now().isoformat()}_{file_obj.name}"
        logger.info(f"Generated GCS path: {gcs_path}")
        
        # Only set uploaded_by if user is authenticated
        uploaded_by = request.user if request.user and request.user.is_authenticated else None
        logger.info(f"Uploaded by user: {uploaded_by}")
        
        file_upload = FileUpload.objects.create(
            datasource=datasource,
            file_name=file_obj.name,
            file_size=file_obj.size,
            gcs_path=gcs_path,
            uploaded_by=uploaded_by,
            status='PENDING'
        )
        logger.info(f"FileUpload record created: ID={file_upload.id}, Status=PENDING")
        
        # Upload to Cloud Storage
        use_gcp = os.getenv('USE_GCP') == 'True'
        logger.info(f"USE_GCP environment variable: {use_gcp}")
        
        if use_gcp:
            logger.info('Initiating GCS upload...')
            try:
                logger.info(f"GCP Project ID: {datasource.account.project.gcp_project_id}")
                logger.info(f"Target Bucket: {datasource.account.gcs_bucket_name}")
                
                gcs_manager = CloudStorageManager(datasource.account.project.gcp_project_id)
                logger.info("CloudStorageManager initialized successfully")
            
                # Save file temporarily
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
                    for chunk in file_obj.chunks():
                        tmp_file.write(chunk)
                    tmp_path = tmp_file.name
                logger.info(f"Temporary file created: {tmp_path}")
                
                # For CSV files: inject metadata columns before uploading to GCS.
                # This ensures _upload_id, _uploaded_at, _file_name appear in
                # every BigQuery row WITHOUT needing a staging table.
                if file_ext == '.csv':
                    enhanced_tmp = tempfile.NamedTemporaryFile(
                        delete=False, suffix='.csv'
                    )
                    enhanced_tmp.close()
                    inject_metadata_into_csv(
                        input_path=tmp_path,
                        output_path=enhanced_tmp.name,
                        upload_id=str(file_upload.upload_id),
                        file_name=file_obj.name,
                    )
                    os.remove(tmp_path)
                    tmp_path = enhanced_tmp.name
                    logger.info(
                        f"Metadata injected into CSV (upload_id={file_upload.upload_id})"
                    )
                
                # Upload to GCS
                logger.info(f"Uploading file to GCS bucket: {datasource.account.gcs_bucket_name}/{gcs_path}")
                upload_result = gcs_manager.upload_file(datasource.account.gcs_bucket_name, gcs_path, tmp_path)
                
                if upload_result:
                    logger.info(f"✓ File successfully uploaded to GCS: {gcs_path}")
                    file_upload.status = 'UPLOADED_TO_GCS'
                    file_upload.save()
                    
                    # Clean up temp file
                    os.remove(tmp_path)
                    logger.info(f"Temporary file cleaned up: {tmp_path}")
                    
                    # Create Cloud Task for BigQuery loading
                    logger.info('Creating Cloud Task for BigQuery load...')
                    tasks_manager = CloudTasksManager(datasource.account.project.gcp_project_id)
                    logger.info("CloudTasksManager initialized successfully")
                    
                    task_payload = {
                        'file_upload_id': file_upload.id,
                        'datasource_id': datasource.id,
                        'gcs_path': gcs_path,
                        'bq_dataset': datasource.account.bq_dataset_name,
                        'bq_table': datasource.bq_table_name,
                    }
                    
                    task_name = tasks_manager.create_task(
                        os.getenv('CLOUD_TASKS_QUEUE', 'default'),
                        os.getenv('CLOUD_TASKS_LOCATION', 'us-central1'),
                        task_payload
                    )
                    logger.info(f"✓ Cloud Task created: {task_name}")
                    logger.info(f"Task Payload: {task_payload}")
                    
                    if task_name:
                        CloudTaskJob.objects.create(
                            file_upload=file_upload,
                            cloud_task_name=task_name,
                            status='PENDING'
                        )
                        logger.info(f"CloudTaskJob record created: ID={file_upload.id}, Task Name={task_name}")
                    else:
                        logger.error("✗ Failed to create Cloud Task (returned None)")
                else:
                    logger.error(f"✗ GCS upload failed for {gcs_path}")
                    file_upload.status = 'FAILED'
                    file_upload.error_message = 'Failed to upload to Cloud Storage'
                    file_upload.save()
                    os.remove(tmp_path)
                    logger.error(f"File upload marked as FAILED - Temp file removed")
                    
            except Exception as e:
                logger.error('=' * 80)
                logger.error(f'✗ GCS UPLOAD FAILED for FileUpload ID: {file_upload.id}')
                logger.error(f'Error Type: {type(e).__name__}')
                logger.error(f'Error Message: {str(e)}')
                logger.error('=' * 80, exc_info=True)
                
                file_upload.status = 'FAILED'
                file_upload.error_message = f'GCS upload error: {str(e)}'
                file_upload.save()
                raise
        else:
            logger.info('GCP integration disabled (USE_GCP=False) - using mock mode')
            # Mock mode: directly mark as uploaded
            file_upload.status = 'UPLOADED_TO_GCS'
            file_upload.save()
            logger.info(f"FileUpload marked as UPLOADED_TO_GCS (mock mode): ID={file_upload.id}")
            
            # Create mock task job
            mock_task_name = f"MOCK_TASK_{file_upload.id}"
            CloudTaskJob.objects.create(
                file_upload=file_upload,
                cloud_task_name=mock_task_name,
                status='PENDING'
            )
            logger.info(f"Mock CloudTaskJob created: Task Name={mock_task_name}")
        
        return Response(
            FileUploadSerializer(file_upload).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def upload(self, request):
        """Handle file upload to a DataSource."""
        datasource_id = request.data.get('datasource_id')
        file_obj = request.FILES.get('file')
        
        if not datasource_id or not file_obj:
            return Response(
                {'error': 'datasource_id and file are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        datasource = get_object_or_404(DataSource, id=datasource_id)
        
        # Validate file type
        allowed_extensions = ['.csv', '.xls', '.xlsx']
        file_ext = os.path.splitext(file_obj.name)[1].lower()
        
        if file_ext not in allowed_extensions:
            return Response(
                {'error': f'File type {file_ext} not allowed. Allowed: {allowed_extensions}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate schema if defined
        if datasource.schema:
            # Schema validation would go here
            pass
        
        # Create FileUpload record
        gcs_path = f"{datasource.gcs_folder_path}{datetime.now().isoformat()}_{file_obj.name}"
        
        # Only set uploaded_by if user is authenticated
        uploaded_by = request.user if request.user and request.user.is_authenticated else None
        
        file_upload = FileUpload.objects.create(
            datasource=datasource,
            file_name=file_obj.name,
            file_size=file_obj.size,
            gcs_path=gcs_path,
            uploaded_by=uploaded_by,
            status='PENDING'
        )
        
        # Upload to Cloud Storage
        if os.getenv('USE_GCP') == 'True':
            gcs_manager = CloudStorageManager(datasource.account.project.gcp_project_id)
            
            # Save file temporarily
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
                for chunk in file_obj.chunks():
                    tmp_file.write(chunk)
                tmp_path = tmp_file.name
            
            # Upload to GCS
            if gcs_manager.upload_file(datasource.account.gcs_bucket_name, gcs_path, tmp_path):
                file_upload.status = 'UPLOADED_TO_GCS'
                file_upload.save()
                
                # Clean up temp file
                os.remove(tmp_path)
                
                # Create Cloud Task for BigQuery loading
                tasks_manager = CloudTasksManager(datasource.account.project.gcp_project_id)
                task_name = tasks_manager.create_task(
                    os.getenv('CLOUD_TASKS_QUEUE', 'default'),
                    os.getenv('CLOUD_TASKS_LOCATION', 'us-central1'),
                    {
                        'file_upload_id': file_upload.id,
                        'datasource_id': datasource.id,
                        'gcs_path': gcs_path,
                        'bq_dataset': datasource.account.bq_dataset_name,
                        'bq_table': datasource.bq_table_name,
                    }
                )
                
                if task_name:
                    CloudTaskJob.objects.create(
                        file_upload=file_upload,
                        cloud_task_name=task_name,
                        status='PENDING'
                    )
            else:
                file_upload.status = 'FAILED'
                file_upload.error_message = 'Failed to upload to Cloud Storage'
                file_upload.save()
                os.remove(tmp_path)
        else:
            # Mock mode: directly mark as uploaded
            file_upload.status = 'UPLOADED_TO_GCS'
            file_upload.save()
            
            # Create mock task job
            CloudTaskJob.objects.create(
                file_upload=file_upload,
                cloud_task_name=f"MOCK_TASK_{file_upload.id}",
                status='PENDING'
            )
        
        return Response(
            FileUploadSerializer(file_upload).data,
            status=status.HTTP_201_CREATED
        )


class ProcessUploadViewSet(viewsets.ViewSet):
    """Handle async processing of file uploads (called by Cloud Tasks)."""
    
    @action(detail=False, methods=['post'])
    def process_upload(self, request):
        """Process a file upload by loading it into BigQuery."""
        file_upload_id = request.data.get('file_upload_id')
        
        file_upload = get_object_or_404(FileUpload, id=file_upload_id)
        datasource = file_upload.datasource
        
        try:
            file_upload.status = 'PROCESSING'
            file_upload.save()
            
            if os.getenv('USE_GCP') == 'True':
                bq_manager = BigQueryManager(datasource.account.project.gcp_project_id)
                
                # Load data from GCS to BigQuery, injecting upload metadata into each row
                job_id = bq_manager.load_from_gcs(
                    datasource.account.bq_dataset_name,
                    datasource.bq_table_name,
                    f"gs://{datasource.account.gcs_bucket_name}/{file_upload.gcs_path}",
                    upload_id=str(file_upload.upload_id),
                    file_name=file_upload.file_name,
                )
                
                if job_id:
                    file_upload.bq_load_job_id = job_id
                    file_upload.status = 'COMPLETED'
                    # output_rows is the actual count returned by the BQ load job
                    file_upload.rows_uploaded = bq_manager.last_output_rows or 0
                    file_upload.completed_at = timezone.now()
                else:
                    raise Exception("BigQuery load job failed")
            else:
                # Mock mode — count actual rows in the uploaded file
                import csv as _csv
                try:
                    from google.cloud import storage as _storage  # noqa — not used in mock
                except ImportError:
                    pass
                row_count = 0
                try:
                    gcs_manager_mock = CloudStorageManager(datasource.account.project.gcp_project_id)
                    import tempfile as _tmp
                    with _tmp.NamedTemporaryFile(delete=False, suffix='.csv') as _tf:
                        _tmp_path = _tf.name
                    if gcs_manager_mock.download_file(
                        datasource.account.gcs_bucket_name, file_upload.gcs_path, _tmp_path
                    ):
                        with open(_tmp_path, 'r', encoding='utf-8-sig', errors='replace') as _f:
                            row_count = sum(1 for _ in _csv.reader(_f)) - 1  # subtract header
                        os.unlink(_tmp_path)
                except Exception:
                    pass  # best-effort; fall back to 0
                file_upload.status = 'COMPLETED'
                file_upload.rows_uploaded = max(row_count, 0)
                file_upload.completed_at = timezone.now()
            
            file_upload.save()
            
            # Update task job status
            if hasattr(file_upload, 'task_job'):
                task_job = file_upload.task_job
                task_job.status = 'COMPLETED'
                task_job.completed_at = timezone.now()
                task_job.save()
            
            return Response(
                FileUploadSerializer(file_upload).data,
                status=status.HTTP_200_OK
            )
        except Exception as e:
            logger.error(f"Error processing upload {file_upload_id}: {e}")
            file_upload.status = 'FAILED'
            file_upload.error_message = str(e)
            file_upload.save()
            
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
