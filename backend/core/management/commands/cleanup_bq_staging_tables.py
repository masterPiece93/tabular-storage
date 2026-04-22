"""
Management command: cleanup_bq_staging_tables

Removes any leftover BigQuery staging tables (created by the old staging-based
load approach) that match the pattern  <table_name>_staging_<timestamp>.

Usage:
    python manage.py cleanup_bq_staging_tables [--dry-run]
"""

import os
import re
from django.core.management.base import BaseCommand
from core.models import Account


STAGING_PATTERN = re.compile(r'^(.+)_staging_\d{20}$')


class Command(BaseCommand):
    help = 'Delete leftover BigQuery staging tables from the old upload approach'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='List tables that would be deleted without actually deleting them',
        )

    def handle(self, *args, **options):
        use_gcp = os.getenv('USE_GCP', 'False') == 'True'
        dry_run = options['dry_run']

        if not use_gcp:
            self.stdout.write(self.style.WARNING(
                'USE_GCP is False — nothing to clean up (no real BQ connection).'
            ))
            return

        from google.cloud import bigquery

        total_found = 0
        total_deleted = 0

        for account in Account.objects.select_related('project').all():
            project_id = account.project.gcp_project_id
            dataset_id = account.bq_dataset_name

            client = bigquery.Client(project=project_id)
            try:
                tables = list(client.list_tables(f"{project_id}.{dataset_id}"))
            except Exception as exc:
                self.stderr.write(
                    self.style.ERROR(
                        f"Cannot list tables for {project_id}.{dataset_id}: {exc}"
                    )
                )
                continue

            for table in tables:
                if STAGING_PATTERN.match(table.table_id):
                    total_found += 1
                    full_ref = f"{project_id}.{dataset_id}.{table.table_id}"
                    if dry_run:
                        self.stdout.write(f"  [DRY RUN] Would delete: {full_ref}")
                    else:
                        try:
                            client.delete_table(full_ref, not_found_ok=True)
                            self.stdout.write(
                                self.style.SUCCESS(f"  ✓ Deleted: {full_ref}")
                            )
                            total_deleted += 1
                        except Exception as exc:
                            self.stderr.write(
                                self.style.ERROR(f"  ✗ Failed to delete {full_ref}: {exc}")
                            )

        if dry_run:
            self.stdout.write(self.style.WARNING(
                f"\nDry run complete. {total_found} staging table(s) found."
            ))
        else:
            self.stdout.write(self.style.SUCCESS(
                f"\nCleanup complete. {total_deleted}/{total_found} staging table(s) deleted."
            ))
