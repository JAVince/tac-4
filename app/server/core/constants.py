"""
Configuration constants for the application.

This module contains reusable constants used across the application,
particularly for file processing and data transformation operations.
"""

# Delimiter used when flattening nested JSON objects into flat column names
# Example: {"user": {"name": "John"}} becomes {"user__name": "John"}
NESTED_FIELD_DELIMITER = "__"

# Delimiter used when creating column names for array indices
# Example: {"tags": ["python", "api"]} becomes {"tags_0": "python", "tags_1": "api"}
ARRAY_INDEX_DELIMITER = "_"
