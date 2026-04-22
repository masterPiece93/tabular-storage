"""
Unit tests for CSVValidator.

Covers header validation, data-type checking, required/nullable modes,
duplicate headers, and extra columns.

Run with:
    cd backend
    python manage.py test core.tests.test_csv_validator
"""

from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile

from core.csv_validator import CSVValidator


def make_csv(content: str) -> SimpleUploadedFile:
    """Helper – wrap a CSV string into a Django uploaded-file object."""
    return SimpleUploadedFile("test.csv", content.encode(), content_type="text/csv")


class TestCSVValidatorHeaders(TestCase):
    """Tests focused on header-level validation."""

    def setUp(self):
        self.schema = {
            "columns": [
                {"name": "name",  "type": "STRING",  "mode": "REQUIRED"},
                {"name": "age",   "type": "INTEGER", "mode": "REQUIRED"},
                {"name": "email", "type": "STRING",  "mode": "NULLABLE"},
            ]
        }
        self.validator = CSVValidator(self.schema)

    def test_valid_headers_pass(self):
        csv = make_csv("name,age,email\nAlice,30,alice@example.com\n")
        is_valid, errors = self.validator.validate_file(csv)
        self.assertTrue(is_valid, errors)

    def test_missing_required_column_fails(self):
        csv = make_csv("name,email\nAlice,alice@example.com\n")
        is_valid, errors = self.validator.validate_file(csv)
        self.assertFalse(is_valid)
        self.assertTrue(any("age" in e.lower() for e in errors),
                        f"Expected 'age' in errors, got: {errors}")

    def test_duplicate_headers_fail(self):
        csv = make_csv("name,age,name\nAlice,30,Alice\n")
        is_valid, errors = self.validator.validate_file(csv)
        self.assertFalse(is_valid)
        self.assertTrue(any("duplicate" in e.lower() for e in errors),
                        f"Expected 'duplicate' in errors, got: {errors}")

    def test_extra_columns_are_allowed(self):
        """Columns not in the schema are accepted (logged as warning only)."""
        csv = make_csv("name,age,email,phone,address\nAlice,30,a@b.com,123,Main St\n")
        is_valid, errors = self.validator.validate_file(csv)
        self.assertTrue(is_valid, errors)

    def test_empty_file_fails(self):
        csv = make_csv("name,age,email\n")  # header only, no data rows
        is_valid, errors = self.validator.validate_file(csv)
        self.assertFalse(is_valid)
        self.assertTrue(any("no data rows" in e.lower() for e in errors),
                        f"Expected 'no data rows' in errors, got: {errors}")


class TestCSVValidatorDataTypes(TestCase):
    """Tests focused on per-column data-type validation."""

    # ── INTEGER ────────────────────────────────────────────────────────────

    def test_valid_integers_pass(self):
        schema = {"columns": [
            {"name": "id",    "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "label", "type": "STRING",  "mode": "NULLABLE"},
        ]}
        csv = make_csv("id,label\n1,alpha\n2,beta\n")
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertTrue(is_valid, errors)

    def test_invalid_integer_fails(self):
        schema = {"columns": [
            {"name": "age", "type": "INTEGER", "mode": "REQUIRED"},
        ]}
        csv = make_csv("age\n30\ntwenty-five\n35\n")
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertFalse(is_valid)
        self.assertTrue(any("age" in e.lower() for e in errors),
                        f"Expected 'age' in errors, got: {errors}")

    # ── FLOAT64 ────────────────────────────────────────────────────────────

    def test_valid_floats_pass(self):
        schema = {"columns": [{"name": "score", "type": "FLOAT64", "mode": "NULLABLE"}]}
        csv = make_csv("score\n95.5\n87.3\n100\n")
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertTrue(is_valid, errors)

    def test_invalid_float_fails(self):
        schema = {"columns": [{"name": "score", "type": "FLOAT64", "mode": "NULLABLE"}]}
        csv = make_csv("score\n95.5\nnot-a-number\n87.3\n")
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertFalse(is_valid)
        self.assertTrue(any("score" in e.lower() for e in errors),
                        f"Expected 'score' in errors, got: {errors}")

    # ── BOOLEAN ────────────────────────────────────────────────────────────

    def test_valid_booleans_pass(self):
        schema = {"columns": [{"name": "active", "type": "BOOLEAN", "mode": "REQUIRED"}]}
        csv = make_csv("active\ntrue\nFALSE\n1\n0\nyes\nno\n")
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertTrue(is_valid, errors)

    def test_invalid_boolean_fails(self):
        schema = {"columns": [{"name": "active", "type": "BOOLEAN", "mode": "REQUIRED"}]}
        csv = make_csv("active\ntrue\nmaybe\nfalse\n")
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertFalse(is_valid)
        self.assertTrue(any("active" in e.lower() for e in errors),
                        f"Expected 'active' in errors, got: {errors}")

    # ── DATE ───────────────────────────────────────────────────────────────

    def test_valid_dates_pass(self):
        schema = {"columns": [{"name": "birth_date", "type": "DATE", "mode": "NULLABLE"}]}
        csv = make_csv("birth_date\n2000-01-15\n1995-12-25\n\n")  # empty = nullable
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertTrue(is_valid, errors)

    def test_invalid_date_fails(self):
        schema = {"columns": [{"name": "event_date", "type": "DATE", "mode": "REQUIRED"}]}
        csv = make_csv("event_date\n2026-04-01\nnot-a-date\n")
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertFalse(is_valid)
        self.assertTrue(any("event_date" in e.lower() for e in errors),
                        f"Expected 'event_date' in errors, got: {errors}")

    # ── NULL handling ──────────────────────────────────────────────────────

    def test_empty_nullable_field_passes(self):
        schema = {"columns": [
            {"name": "name",  "type": "STRING",  "mode": "REQUIRED"},
            {"name": "email", "type": "STRING",  "mode": "NULLABLE"},
        ]}
        csv = make_csv("name,email\nAlice,\nBob,bob@example.com\n")
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertTrue(is_valid, errors)

    def test_empty_required_field_fails(self):
        schema = {"columns": [
            {"name": "name", "type": "STRING", "mode": "REQUIRED"},
            {"name": "age",  "type": "INTEGER", "mode": "REQUIRED"},
        ]}
        # Row 2 has an explicitly blank 'name' cell (not just an empty line, which DictReader skips)
        csv = make_csv("name,age\nAlice,30\n,25\nBob,35\n")
        is_valid, errors = CSVValidator(schema).validate_file(csv)
        self.assertFalse(is_valid)
        self.assertTrue(any("name" in e.lower() for e in errors),
                        f"Expected 'name' in errors, got: {errors}")
