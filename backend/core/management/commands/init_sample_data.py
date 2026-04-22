"""
Management command to initialize sample data for testing.
"""

import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import GCPProject, Account, DataSource


class Command(BaseCommand):
    help = 'Initialize sample data for testing the application'

    def handle(self, *args, **options):
        # Get GCP project IDs from environment variables or use defaults
        gcp_project_ids = os.getenv('GCP_PROJECT_IDS', 'primary-project-123,secondary-project-456')
        project_id_list = [pid.strip() for pid in gcp_project_ids.split(',')]
        
        # Use the first two project IDs, or create defaults if less than 2
        primary_project_id = project_id_list[0] if len(project_id_list) > 0 else 'primary-project-123'
        secondary_project_id = project_id_list[1] if len(project_id_list) > 1 else 'secondary-project-456'
        
        self.stdout.write(self.style.WARNING(f'\nUsing GCP Project IDs from environment:'))
        self.stdout.write(self.style.WARNING(f'  Primary: {primary_project_id}'))
        self.stdout.write(self.style.WARNING(f'  Secondary: {secondary_project_id}'))
        
        # Create a superuser if it doesn't exist
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
            self.stdout.write(self.style.SUCCESS('Created superuser: admin'))

        # Create a test user
        test_user, created = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'testuser@example.com',
                'first_name': 'Test',
                'last_name': 'User'
            }
        )
        if created:
            test_user.set_password('testuser123')
            test_user.save()
            self.stdout.write(self.style.SUCCESS(f'Created user: {test_user.username}'))

        # Create sample GCP projects
        primary_project, created = GCPProject.objects.get_or_create(
            gcp_project_id=primary_project_id,
            defaults={
                'name': 'Primary Project',
                'description': 'Primary GCP project for testing',
                'created_by': test_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created project: {primary_project.name}'))

        secondary_project, created = GCPProject.objects.get_or_create(
            gcp_project_id=secondary_project_id,
            defaults={
                'name': 'Secondary Project',
                'description': 'Secondary GCP project for cross-project testing',
                'created_by': test_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created project: {secondary_project.name}'))

        # Create sample accounts
        account1, created = Account.objects.get_or_create(
            project=primary_project,
            name='Finance Account',
            defaults={
                'description': 'Financial data storage account',
                'bq_dataset_name': 'account_1_finance',
                'gcs_bucket_name': 'account-1-finance',
                'created_by': test_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created account: {account1.name}'))

        account2, created = Account.objects.get_or_create(
            project=secondary_project,
            name='Operations Account',
            defaults={
                'description': 'Operational data storage account',
                'bq_dataset_name': 'account_2_operations',
                'gcs_bucket_name': 'account-2-operations',
                'created_by': test_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created account: {account2.name}'))

        # Create sample datasources
        schema_sales = {
            'columns': [
                {'name': 'transaction_id', 'type': 'STRING', 'mode': 'REQUIRED'},
                {'name': 'date', 'type': 'DATE', 'mode': 'REQUIRED'},
                {'name': 'amount', 'type': 'FLOAT64', 'mode': 'REQUIRED'},
                {'name': 'product', 'type': 'STRING', 'mode': 'NULLABLE'},
                {'name': 'region', 'type': 'STRING', 'mode': 'NULLABLE'},
            ]
        }

        datasource1, created = DataSource.objects.get_or_create(
            account=account1,
            name='Sales Transactions',
            defaults={
                'description': 'Daily sales transaction data',
                'bq_table_name': 'table_1_sales_transactions',
                'gcs_folder_path': 'datasource/1/sales_transactions/',
                'schema': schema_sales,
                'created_by': test_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created datasource: {datasource1.name}'))

        schema_logs = {
            'columns': [
                {'name': 'timestamp', 'type': 'TIMESTAMP', 'mode': 'REQUIRED'},
                {'name': 'event_type', 'type': 'STRING', 'mode': 'REQUIRED'},
                {'name': 'user_id', 'type': 'STRING', 'mode': 'NULLABLE'},
                {'name': 'details', 'type': 'STRING', 'mode': 'NULLABLE'},
            ]
        }

        datasource2, created = DataSource.objects.get_or_create(
            account=account2,
            name='Application Logs',
            defaults={
                'description': 'Application event logs',
                'bq_table_name': 'table_2_application_logs',
                'gcs_folder_path': 'datasource/2/application_logs/',
                'schema': schema_logs,
                'created_by': test_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created datasource: {datasource2.name}'))

        self.stdout.write(self.style.SUCCESS('\nSample data initialization complete!'))
        self.stdout.write(self.style.WARNING('\nYou can login to the admin panel with:'))
        self.stdout.write(self.style.WARNING('Username: admin'))
        self.stdout.write(self.style.WARNING('Password: admin123'))
