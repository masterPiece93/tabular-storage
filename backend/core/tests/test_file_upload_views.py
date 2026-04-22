"""
Integration tests for FileUploadViewSet — CSV validation gate.

These tests verify that CSV validation runs *before* any GCS / BigQuery
interaction, and that invalid files are rejected with HTTP 400.

Run with:
    cd backend
    python manage.py test core.tests.test_file_upload_views
"""

from unittest.mock import patch, MagicMock

from django.test import TestCase
from django.contrib.auth.models import User
from django.test import RequestFactory
from django.core.files.uploadedfile import SimpleUploadedFile

from core.models import GCPProject, Account, DataSource
from core.views import FileUploadViewSet


# ── helpers ────────────────────────────────────────────────────────────────

def make_csv(headers: list[str], rows: list[list], extra_col: bool = False) -> SimpleUploadedFile:
    """Build an in-memory CSV file from headers + rows."""
    lines = [",".join(headers) + (",extra_column" if extra_col else "")]
    for row in rows:
        line = ",".join(str(v) for v in row)
        if extra_col:
            line += ",extra_value"
        lines.append(line)
    content = "\n".join(lines) + "\n"
    return SimpleUploadedFile("test.csv", content.encode(), content_type="text/csv")


def call_viewset(viewset_class, request):
    """Attach minimum required attributes and call .create()."""
    vs = viewset_class()
    vs.format_kwarg = None
    vs.kwargs = {}
    vs.request = request
    vs.action = "create"
    return vs.create(request)


# ── base fixture ───────────────────────────────────────────────────────────

class FileUploadViewSetBase(TestCase):
    """Shared fixtures for FileUploadViewSet tests."""

    SCHEMA = {
        "columns": [
            {"name": "name",  "type": "STRING",  "mode": "REQUIRED"},
            {"name": "age",   "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "email", "type": "STRING",  "mode": "NULLABLE"},
        ]
    }

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user("testuser", "test@test.com", "password")

        self.project = GCPProject.objects.create(
            name="Test Project",
            gcp_project_id="test-project-123",
            created_by=self.user,
        )
        self.account = Account.objects.create(
            project=self.project,
            name="Test Account",
            bq_dataset_name="test_dataset",
            gcs_bucket_name="test-bucket",
            created_by=self.user,
        )
        self.datasource = DataSource.objects.create(
            account=self.account,
            name="Test DataSource",
            bq_table_name="test_table",
            gcs_folder_path="test_folder/",
            schema=self.SCHEMA,
        )

    def _post(self, csv_file: SimpleUploadedFile):
        """Build a POST request aimed at the upload endpoint.

        The view reads ``request.data.get('datasource')`` and
        ``request.FILES.get('file')``, so we populate both manually after
        creating a bare POST request (bypassing DRF's multipart parser so the
        file pointer is not consumed before the view reads it).
        """
        request = self.factory.post("/api/uploads/upload/", data={})
        request.user = self.user
        request.data = {"datasource": str(self.datasource.id)}
        csv_file.seek(0)
        request.FILES["file"] = csv_file
        return request


# ── validation-gate tests ──────────────────────────────────────────────────

class TestValidationGate(FileUploadViewSetBase):
    """
    CSV validation must fire before any GCP call is made.
    GCP calls are patched so tests work without credentials.
    """

    @patch("core.views.CloudStorageManager", autospec=True)
    @patch("core.views.CloudTasksManager", autospec=True)
    def test_valid_csv_returns_201(self, mock_tasks, mock_gcs):
        """A CSV that matches the schema is accepted (HTTP 201)."""
        mock_gcs.return_value.upload_file.return_value = "gs://test-bucket/path/test.csv"

        csv = make_csv(
            headers=["name", "age", "email"],
            rows=[["Alice", "30", "alice@example.com"],
                  ["Bob",   "25", "bob@example.com"]],
        )
        response = call_viewset(FileUploadViewSet, self._post(csv))
        self.assertEqual(response.status_code, 201,
                         f"Expected 201, got {response.status_code}: {getattr(response, 'data', '')}")

    def test_missing_required_column_returns_400(self):
        """CSV missing a required column is rejected before touching GCS."""
        csv = make_csv(
            headers=["name", "email"],          # 'age' is missing
            rows=[["Alice", "alice@example.com"]],
        )
        response = call_viewset(FileUploadViewSet, self._post(csv))
        self.assertEqual(response.status_code, 400)
        self.assertIn("CSV validation failed", response.data.get("error", ""))

    def test_invalid_integer_returns_400(self):
        """CSV with a non-integer value in an INTEGER column is rejected."""
        csv = make_csv(
            headers=["name", "age", "email"],
            rows=[["Alice", "thirty", "alice@example.com"]],  # 'thirty' is not an int
        )
        response = call_viewset(FileUploadViewSet, self._post(csv))
        self.assertEqual(response.status_code, 400)
        self.assertIn("CSV validation failed", response.data.get("error", ""))

    def test_extra_columns_are_accepted(self):
        """Extra columns in the CSV (not in the schema) do not cause rejection."""
        csv = make_csv(
            headers=["name", "age", "email"],
            rows=[["Alice", "30", "alice@example.com"]],
            extra_col=True,
        )
        # Only test the validator directly — we don't want to mock GCS in this case
        from core.csv_validator import CSVValidator
        csv.seek(0)
        is_valid, errors = CSVValidator(self.SCHEMA).validate_file(csv)
        self.assertTrue(is_valid, f"Extra columns should not fail validation: {errors}")


# ── datasource-without-schema tests ───────────────────────────────────────

class TestUploadWithoutSchema(FileUploadViewSetBase):
    """
    A DataSource with no schema defined should skip validation and accept
    any well-formed CSV.
    """

    def setUp(self):
        super().setUp()
        # schema={} (empty dict) — DataSource.schema is NOT NULL so we use an
        # empty dict instead of None. An empty columns list means validation is skipped.
        self.datasource_no_schema = DataSource.objects.create(
            account=self.account,
            name="Schemaless DataSource",
            bq_table_name="schemaless_table",
            gcs_folder_path="schemaless_folder/",
            schema={},
        )

    @patch("core.views.CloudStorageManager", autospec=True)
    @patch("core.views.CloudTasksManager", autospec=True)
    def test_any_csv_accepted_when_no_schema(self, mock_tasks, mock_gcs):
        mock_gcs.return_value.upload_file.return_value = "gs://test-bucket/path/test.csv"

        csv = make_csv(
            headers=["foo", "bar", "baz"],
            rows=[["1", "2", "3"]],
        )
        request = self.factory.post("/api/uploads/upload/", data={})
        request.user = self.user
        request.data = {"datasource": str(self.datasource_no_schema.id)}
        csv.seek(0)
        request.FILES["file"] = csv

        response = call_viewset(FileUploadViewSet, request)
        # Without schema columns, validation is skipped — expect 2xx
        self.assertIn(response.status_code, [201, 200],
                      f"Expected 2xx, got {response.status_code}: {getattr(response, 'data', '')}")
