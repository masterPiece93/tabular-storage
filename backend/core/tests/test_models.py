"""
Tests for the core application.
"""

from django.test import TestCase
from django.contrib.auth.models import User
from core.models import GCPProject, Account, DataSource, FileUpload


class GCPProjectModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@test.com', 'password')

    def test_create_gcp_project(self):
        project = GCPProject.objects.create(
            name='Test Project',
            gcp_project_id='test-project-123',
            created_by=self.user
        )
        self.assertEqual(project.name, 'Test Project')
        self.assertEqual(project.gcp_project_id, 'test-project-123')
        self.assertTrue(project.is_active)

    def test_gcp_project_string_representation(self):
        project = GCPProject.objects.create(
            name='Test Project',
            gcp_project_id='test-project-123',
            created_by=self.user
        )
        self.assertEqual(str(project), 'Test Project (test-project-123)')


class AccountModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@test.com', 'password')
        self.project = GCPProject.objects.create(
            name='Test Project',
            gcp_project_id='test-project-123',
            created_by=self.user
        )

    def test_create_account(self):
        account = Account.objects.create(
            project=self.project,
            name='Test Account',
            bq_dataset_name='dataset_test',
            gcs_bucket_name='bucket-test',
            created_by=self.user
        )
        self.assertEqual(account.name, 'Test Account')
        self.assertEqual(account.project, self.project)

    def test_unique_account_per_project(self):
        Account.objects.create(
            project=self.project,
            name='Test Account',
            bq_dataset_name='dataset_test',
            gcs_bucket_name='bucket-test',
            created_by=self.user
        )
        with self.assertRaises(Exception):
            Account.objects.create(
                project=self.project,
                name='Test Account',
                bq_dataset_name='dataset_test2',
                gcs_bucket_name='bucket-test2',
                created_by=self.user
            )


class DataSourceModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@test.com', 'password')
        self.project = GCPProject.objects.create(
            name='Test Project',
            gcp_project_id='test-project-123',
            created_by=self.user
        )
        self.account = Account.objects.create(
            project=self.project,
            name='Test Account',
            bq_dataset_name='dataset_test',
            gcs_bucket_name='bucket-test',
            created_by=self.user
        )

    def test_create_datasource(self):
        schema = {
            'columns': [
                {'name': 'id', 'type': 'INTEGER', 'mode': 'REQUIRED'},
                {'name': 'name', 'type': 'STRING', 'mode': 'NULLABLE'},
            ]
        }
        datasource = DataSource.objects.create(
            account=self.account,
            name='Test DataSource',
            bq_table_name='table_test',
            gcs_folder_path='datasource/test/',
            schema=schema,
            created_by=self.user
        )
        self.assertEqual(datasource.name, 'Test DataSource')
        self.assertEqual(datasource.schema_version, 1)

    def test_schema_versioning(self):
        schema = {'columns': []}
        datasource = DataSource.objects.create(
            account=self.account,
            name='Test DataSource',
            bq_table_name='table_test',
            gcs_folder_path='datasource/test/',
            schema=schema,
            created_by=self.user
        )
        self.assertEqual(datasource.schema_version, 1)
        
        datasource.schema = {'columns': [{'name': 'new_col'}]}
        datasource.schema_version = 2
        datasource.save()
        
        datasource.refresh_from_db()
        self.assertEqual(datasource.schema_version, 2)


class FileUploadModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@test.com', 'password')
        self.project = GCPProject.objects.create(
            name='Test Project',
            gcp_project_id='test-project-123',
            created_by=self.user
        )
        self.account = Account.objects.create(
            project=self.project,
            name='Test Account',
            bq_dataset_name='dataset_test',
            gcs_bucket_name='bucket-test',
            created_by=self.user
        )
        self.datasource = DataSource.objects.create(
            account=self.account,
            name='Test DataSource',
            bq_table_name='table_test',
            gcs_folder_path='datasource/test/',
            created_by=self.user
        )

    def test_create_file_upload(self):
        upload = FileUpload.objects.create(
            datasource=self.datasource,
            file_name='test.csv',
            file_size=1024,
            gcs_path='datasource/test/test.csv',
            uploaded_by=self.user
        )
        self.assertEqual(upload.file_name, 'test.csv')
        self.assertEqual(upload.status, 'PENDING')
        self.assertEqual(upload.rows_uploaded, 0)

    def test_file_upload_status_progression(self):
        upload = FileUpload.objects.create(
            datasource=self.datasource,
            file_name='test.csv',
            file_size=1024,
            gcs_path='datasource/test/test.csv',
            uploaded_by=self.user
        )
        
        # Simulate status progression
        upload.status = 'UPLOADED_TO_GCS'
        upload.save()
        upload.refresh_from_db()
        self.assertEqual(upload.status, 'UPLOADED_TO_GCS')
        
        upload.status = 'PROCESSING'
        upload.save()
        upload.refresh_from_db()
        self.assertEqual(upload.status, 'PROCESSING')
        
        upload.status = 'COMPLETED'
        upload.rows_uploaded = 1000
        upload.save()
        upload.refresh_from_db()
        self.assertEqual(upload.status, 'COMPLETED')
        self.assertEqual(upload.rows_uploaded, 1000)
