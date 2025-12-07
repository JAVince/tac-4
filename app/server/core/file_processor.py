import json
import pandas as pd
import sqlite3
import io
import re
from typing import Dict, Any, List, Set
from .sql_security import (
    execute_query_safely,
    validate_identifier,
    SQLSecurityError
)
from .constants import NESTED_FIELD_DELIMITER, ARRAY_INDEX_DELIMITER

def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize table name for SQLite by removing/replacing bad characters
    and validating against SQL injection
    """
    # Remove file extension if present
    if '.' in table_name:
        table_name = table_name.rsplit('.', 1)[0]
    
    # Replace bad characters with underscores
    sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', table_name)
    
    # Ensure it starts with a letter or underscore
    if sanitized and not sanitized[0].isalpha() and sanitized[0] != '_':
        sanitized = '_' + sanitized
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = 'table'
    
    # Validate the sanitized name
    try:
        validate_identifier(sanitized, "table")
    except SQLSecurityError:
        # If validation fails, use a safe default
        sanitized = f"table_{hash(table_name) % 100000}"
    
    return sanitized

def convert_csv_to_sqlite(csv_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert CSV file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Read CSV into pandas DataFrame
        df = pd.read_csv(io.BytesIO(csv_content))
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting CSV to SQLite: {str(e)}")

def convert_json_to_sqlite(json_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSON file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Parse JSON
        data = json.loads(json_content.decode('utf-8'))
        
        # Ensure it's a list of objects
        if not isinstance(data, list):
            raise ValueError("JSON must be an array of objects")
        
        if not data:
            raise ValueError("JSON array is empty")
        
        # Convert to pandas DataFrame
        df = pd.DataFrame(data)
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting JSON to SQLite: {str(e)}")

def flatten_json_record(obj: Any, parent_key: str = "") -> Dict[str, Any]:
    """
    Recursively flatten a nested JSON object into a flat dictionary.

    - Nested dictionaries are flattened using NESTED_FIELD_DELIMITER (e.g., "user__name")
    - Nested lists are flattened using ARRAY_INDEX_DELIMITER with index notation (e.g., "tags_0", "tags_1")
    - Primitive values (strings, numbers, booleans, None) are kept as-is

    Args:
        obj: The object to flatten (dict, list, or primitive value)
        parent_key: The parent key path (used for recursion)

    Returns:
        A flat dictionary with concatenated keys
    """
    items = {}

    if isinstance(obj, dict):
        # Handle nested dictionaries
        for key, value in obj.items():
            new_key = f"{parent_key}{NESTED_FIELD_DELIMITER}{key}" if parent_key else key
            # Recursively flatten
            flattened = flatten_json_record(value, new_key)
            items.update(flattened)

    elif isinstance(obj, list):
        # Handle nested lists with index notation
        for idx, item in enumerate(obj):
            new_key = f"{parent_key}{ARRAY_INDEX_DELIMITER}{idx}"
            # Recursively flatten each list item
            flattened = flatten_json_record(item, new_key)
            items.update(flattened)

    else:
        # Base case: primitive value (string, number, boolean, None)
        items[parent_key] = obj

    return items

def discover_jsonl_schema(jsonl_content: bytes) -> Set[str]:
    """
    Scan through entire JSONL file to discover all possible field names.
    This handles schema evolution where different records may have different fields.

    Args:
        jsonl_content: The raw JSONL file content as bytes

    Returns:
        A set of all unique flattened field names found across all records

    Raises:
        ValueError: If no valid JSON records are found or if parsing fails
    """
    all_fields = set()
    lines = jsonl_content.decode('utf-8').strip().split('\n')
    valid_records = 0

    for line_num, line in enumerate(lines, 1):
        line = line.strip()
        if not line:
            continue

        try:
            record = json.loads(line)
            flattened = flatten_json_record(record)
            all_fields.update(flattened.keys())
            valid_records += 1
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON on line {line_num}: {str(e)}")

    if valid_records == 0:
        raise ValueError("No valid JSON records found in JSONL file")

    return all_fields

def convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSONL (JSON Lines) file content to SQLite table.

    JSONL files contain one JSON object per line. This function:
    1. Discovers all possible fields across all records (handles schema evolution)
    2. Flattens nested structures using configurable delimiters
    3. Creates a pandas DataFrame with all discovered columns
    4. Writes to SQLite database

    Args:
        jsonl_content: The raw JSONL file content as bytes
        table_name: The desired name for the SQLite table

    Returns:
        Dictionary containing:
        - table_name: The sanitized table name
        - schema: Dictionary mapping column names to SQLite types
        - row_count: Number of rows inserted
        - sample_data: List of sample records (up to 5)

    Raises:
        Exception: If parsing or database operations fail
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)

        # First pass: Discover all possible fields across all records
        all_fields = discover_jsonl_schema(jsonl_content)

        # Second pass: Parse and flatten all records
        records = []
        lines = jsonl_content.decode('utf-8').strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            record = json.loads(line)
            flattened = flatten_json_record(record)

            # Ensure all discovered fields are present (fill missing with None)
            complete_record = {field: flattened.get(field) for field in all_fields}
            records.append(complete_record)

        if not records:
            raise ValueError("No valid records found in JSONL file")

        # Convert to pandas DataFrame
        df = pd.DataFrame(records)

        # Clean column names (lowercase, replace spaces/dashes with underscores)
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]

        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")

        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)

        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()

        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type

        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]

        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]

        conn.close()

        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }

    except Exception as e:
        raise Exception(f"Error converting JSONL to SQLite: {str(e)}")