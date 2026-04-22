"""
CSV Validation utility for validating uploaded files against DataSource schema.
"""

import csv
import logging
from typing import Dict, List, Tuple, Any, Optional
from io import StringIO, BytesIO

logger = logging.getLogger(__name__)


class CSVValidationError(Exception):
    """Raised when CSV validation fails."""
    pass


class CSVValidator:
    """Validates CSV files against a DataSource schema."""
    
    def __init__(self, schema: Dict[str, Any]):
        """
        Initialize validator with a schema.
        
        Args:
            schema: Schema dict with 'columns' list containing:
                - name: Column name
                - type: Data type (STRING, INTEGER, FLOAT64, DATE, etc.)
                - mode: REQUIRED or NULLABLE
                - description: Column description
        """
        self.schema = schema
        self.columns = {col['name']: col for col in schema.get('columns', [])}
        self.required_columns = {
            col['name'] for col in schema.get('columns', [])
            if col.get('mode') == 'REQUIRED'
        }
        self.validation_errors = []
    
    def validate_file(self, file_obj) -> Tuple[bool, List[str]]:
        """
        Validate a file against the schema.
        
        Args:
            file_obj: Django UploadedFile object or file-like object
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        self.validation_errors = []
        
        try:
            # Read file content
            if isinstance(file_obj, bytes):
                content = file_obj.decode('utf-8')
            elif hasattr(file_obj, 'read'):
                content = file_obj.read()
                if isinstance(content, bytes):
                    content = content.decode('utf-8')
                # Reset file pointer for potential re-read
                if hasattr(file_obj, 'seek'):
                    file_obj.seek(0)
            else:
                content = str(file_obj)
            
            # Parse CSV
            csv_reader = csv.DictReader(StringIO(content))
            
            # Validate headers
            if not csv_reader.fieldnames:
                self.validation_errors.append("CSV file has no headers")
                return False, self.validation_errors
            
            self._validate_headers(csv_reader.fieldnames)
            
            # Validate rows
            data_row_count = 0
            row_num = 2  # Start from row 2 (row 1 is header)
            for row in csv_reader:
                data_row_count += 1
                self._validate_row(row, row_num)
                row_num += 1
            
            # Check if any data rows were found
            if data_row_count == 0:
                self.validation_errors.append("CSV file has no data rows")
                return False, self.validation_errors
            
            if self.validation_errors:
                return False, self.validation_errors
            
            logger.info(f"CSV validation passed. Processed {data_row_count} data rows")
            return True, []
            
        except csv.Error as e:
            self.validation_errors.append(f"CSV parsing error: {e}")
            return False, self.validation_errors
        except Exception as e:
            self.validation_errors.append(f"Validation error: {str(e)}")
            logger.error(f"CSV validation error: {e}", exc_info=True)
            return False, self.validation_errors
    
    def _validate_headers(self, csv_headers: List[str]) -> None:
        """Validate that CSV headers match schema."""
        csv_header_set = set(csv_headers)
        schema_header_set = set(self.columns.keys())
        
        # Check for missing required columns
        missing_cols = self.required_columns - csv_header_set
        if missing_cols:
            self.validation_errors.append(
                f"Missing required columns: {', '.join(sorted(missing_cols))}"
            )
        
        # Check for extra columns not in schema
        extra_cols = csv_header_set - schema_header_set
        if extra_cols:
            logger.warning(f"CSV has extra columns not in schema: {', '.join(sorted(extra_cols))}")
            # Note: We allow extra columns as they might be used in future
            # But we log a warning
        
        # Check for duplicate headers
        if len(csv_headers) != len(csv_header_set):
            duplicates = [h for h in csv_headers if csv_headers.count(h) > 1]
            self.validation_errors.append(
                f"Duplicate column headers: {', '.join(set(duplicates))}"
            )
    
    def _validate_row(self, row: Dict[str, str], row_num: int) -> None:
        """Validate a single row."""
        # Check for missing required values
        for col_name in self.required_columns:
            if col_name not in row or row[col_name] is None or row[col_name].strip() == '':
                self.validation_errors.append(
                    f"Row {row_num}: Missing required value for column '{col_name}'"
                )
                # Stop after first few errors to avoid overwhelming output
                if len(self.validation_errors) > 10:
                    self.validation_errors.append(
                        "... (and possibly more errors - showing first 10 rows)"
                    )
                    break
        
        # Validate data types
        for col_name, col_def in self.columns.items():
            if col_name not in row:
                continue
            
            value = row[col_name]
            if value is None or value.strip() == '':
                # Skip empty values for non-required columns
                if col_def.get('mode') != 'REQUIRED':
                    continue
            
            # Validate type
            col_type = col_def.get('type', 'STRING').upper()
            try:
                self._validate_data_type(value, col_type)
            except ValueError as e:
                if len(self.validation_errors) < 10:
                    self.validation_errors.append(
                        f"Row {row_num}, Column '{col_name}': {str(e)}"
                    )
    
    @staticmethod
    def _validate_data_type(value: str, data_type: str) -> None:
        """Validate that a value matches its data type."""
        if not value or value.strip() == '':
            return  # Empty values are handled separately
        
        value = value.strip()
        
        if data_type in ('INTEGER', 'INT64'):
            try:
                int(value)
            except ValueError:
                raise ValueError(f"Expected INTEGER, got '{value}'")
        
        elif data_type in ('FLOAT', 'FLOAT64', 'NUMERIC', 'DECIMAL'):
            try:
                float(value)
            except ValueError:
                raise ValueError(f"Expected FLOAT, got '{value}'")
        
        elif data_type == 'BOOLEAN':
            if value.lower() not in ('true', 'false', '0', '1', 'yes', 'no', 't', 'f', 'y', 'n'):
                raise ValueError(f"Expected BOOLEAN, got '{value}'")
        
        elif data_type == 'DATE':
            # Accept common date formats: YYYY-MM-DD, MM/DD/YYYY, etc.
            valid_date_formats = ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%Y/%m/%d']
            from datetime import datetime
            valid = False
            for fmt in valid_date_formats:
                try:
                    datetime.strptime(value, fmt)
                    valid = True
                    break
                except ValueError:
                    continue
            if not valid:
                raise ValueError(f"Expected DATE (YYYY-MM-DD format), got '{value}'")
        
        elif data_type == 'TIMESTAMP':
            from datetime import datetime
            try:
                # Try ISO format
                datetime.fromisoformat(value.replace('Z', '+00:00'))
            except ValueError:
                raise ValueError(f"Expected TIMESTAMP (ISO format), got '{value}'")
        
        elif data_type == 'STRING':
            # Any string is valid
            pass
        
        else:
            # For unknown types, just accept as string
            logger.warning(f"Unknown data type {data_type}, treating as STRING")
    
    def get_schema_info(self) -> str:
        """Get human-readable schema information."""
        info = "Expected Schema:\n"
        for col in self.schema.get('columns', []):
            mode = col.get('mode', 'NULLABLE')
            col_type = col.get('type', 'STRING')
            info += f"  - {col['name']}: {col_type} ({mode})\n"
        return info


def validate_csv_against_schema(file_obj, schema: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Convenience function to validate a CSV file against a schema.
    
    Args:
        file_obj: File object to validate
        schema: Schema dictionary
        
    Returns:
        Tuple of (is_valid, error_messages)
    """
    validator = CSVValidator(schema)
    return validator.validate_file(file_obj)
