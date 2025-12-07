import pytest
import json
import pandas as pd
import sqlite3
import os
import io
from pathlib import Path
from unittest.mock import patch
from core.file_processor import (
    convert_csv_to_sqlite,
    convert_json_to_sqlite,
    convert_jsonl_to_sqlite,
    flatten_json_record
)


@pytest.fixture
def test_db():
    """Create an in-memory test database"""
    # Create in-memory database
    conn = sqlite3.connect(':memory:')
    
    # Patch the database connection to use our in-memory database
    with patch('core.file_processor.sqlite3.connect') as mock_connect:
        mock_connect.return_value = conn
        yield conn
    
    conn.close()


@pytest.fixture
def test_assets_dir():
    """Get the path to test assets directory"""
    return Path(__file__).parent.parent / "assets"


class TestFileProcessor:
    
    def test_convert_csv_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real CSV file
        csv_file = test_assets_dir / "test_users.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 4  # 4 users in test file
        assert len(result['sample_data']) <= 5  # Should return up to 5 samples
        
        # Verify schema has expected columns (cleaned names)
        assert 'name' in result['schema']
        assert 'age' in result['schema'] 
        assert 'city' in result['schema']
        assert 'email' in result['schema']
        
        # Verify sample data structure and content
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['age'] == 25
        assert john_data['city'] == 'New York'
        assert john_data['email'] == 'john@example.com'
    
    def test_convert_csv_to_sqlite_column_cleaning(self, test_db, test_assets_dir):
        # Test column name cleaning with real file
        csv_file = test_assets_dir / "column_names.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "test_users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify columns were cleaned in the schema
        assert 'full_name' in result['schema']
        assert 'birth_date' in result['schema']
        assert 'email_address' in result['schema']
        assert 'phone_number' in result['schema']
        
        # Verify sample data has cleaned column names and actual content
        sample = result['sample_data'][0]
        assert 'full_name' in sample
        assert 'birth_date' in sample
        assert 'email_address' in sample
        assert sample['full_name'] == 'John Doe'
        assert sample['birth_date'] == '1990-01-15'
    
    def test_convert_csv_to_sqlite_with_inconsistent_data(self, test_db, test_assets_dir):
        # Test with CSV that has inconsistent row lengths - should raise error
        csv_file = test_assets_dir / "invalid.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "inconsistent_table"
        
        # Pandas will fail on inconsistent CSV data
        with pytest.raises(Exception) as exc_info:
            convert_csv_to_sqlite(csv_data, table_name)
        
        assert "Error converting CSV to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSON file
        json_file = test_assets_dir / "test_products.json"
        with open(json_file, 'rb') as f:
            json_data = f.read()
        
        table_name = "products"
        result = convert_json_to_sqlite(json_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 3  # 3 products in test file
        assert len(result['sample_data']) == 3
        
        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'price' in result['schema']
        assert 'category' in result['schema']
        assert 'in_stock' in result['schema']
        
        # Verify sample data structure and content
        laptop_data = next((item for item in result['sample_data'] if item['name'] == 'Laptop'), None)
        assert laptop_data is not None
        assert laptop_data['price'] == 999.99
        assert laptop_data['category'] == 'Electronics'
        assert laptop_data['in_stock'] == True
    
    def test_convert_json_to_sqlite_invalid_json(self):
        # Test with invalid JSON
        json_data = b'invalid json'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "Error converting JSON to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_not_array(self):
        # Test with JSON that's not an array
        json_data = b'{"name": "John", "age": 25}'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "JSON must be an array of objects" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_empty_array(self):
        # Test with empty JSON array
        json_data = b'[]'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)

        assert "JSON array is empty" in str(exc_info.value)

    # JSONL Tests

    def test_flatten_json_record_simple_nested_object(self):
        # Test simple nested object
        obj = {"user": {"name": "John", "age": 30}}
        result = flatten_json_record(obj)
        assert result == {"user__name": "John", "user__age": 30}

    def test_flatten_json_record_nested_array(self):
        # Test nested array
        obj = {"tags": ["python", "api"]}
        result = flatten_json_record(obj)
        assert result == {"tags_0": "python", "tags_1": "api"}

    def test_flatten_json_record_deeply_nested(self):
        # Test deeply nested structure
        obj = {"a": {"b": {"c": 1}}}
        result = flatten_json_record(obj)
        assert result == {"a__b__c": 1}

    def test_flatten_json_record_mixed_nesting(self):
        # Test mixed nesting: objects containing arrays
        obj = {"user": {"tags": ["admin", "user"]}}
        result = flatten_json_record(obj)
        assert result == {"user__tags_0": "admin", "user__tags_1": "user"}

    def test_flatten_json_record_empty_objects(self):
        # Test empty object
        obj = {}
        result = flatten_json_record(obj)
        assert result == {}

    def test_flatten_json_record_null_values(self):
        # Test null values
        obj = {"name": "John", "age": None}
        result = flatten_json_record(obj)
        assert result == {"name": "John", "age": None}

    def test_convert_jsonl_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSONL file
        jsonl_file = test_assets_dir / "test_events.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "events"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result

        # Test the returned data
        assert result['row_count'] == 3  # 3 events in test file
        assert len(result['sample_data']) == 3

        # Verify schema has expected columns (including 'amount' from line 3)
        assert 'id' in result['schema']
        assert 'event' in result['schema']
        assert 'user' in result['schema']
        assert 'timestamp' in result['schema']
        assert 'amount' in result['schema']  # Schema evolution: only in record 3

        # Verify sample data structure and content
        login_data = next((item for item in result['sample_data'] if item['event'] == 'login'), None)
        assert login_data is not None
        assert login_data['id'] == 1
        assert login_data['user'] == 'john'
        assert login_data['amount'] is None  # This record doesn't have amount

        # Verify record with amount
        purchase_data = next((item for item in result['sample_data'] if item['event'] == 'purchase'), None)
        assert purchase_data is not None
        assert purchase_data['amount'] == 99.99

    def test_convert_jsonl_to_sqlite_with_nested_structures(self, test_db, test_assets_dir):
        # Load JSONL file with nested structures
        jsonl_file = test_assets_dir / "test_nested.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "nested_data"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert result['row_count'] == 3

        # Verify flattened columns exist
        assert 'user__name' in result['schema']
        assert 'user__email' in result['schema']
        assert 'user__address__city' in result['schema']
        assert 'user__address__zip' in result['schema']

        # Verify array columns (tags_0, tags_1, tags_2 for max 3 elements)
        assert 'tags_0' in result['schema']
        assert 'tags_1' in result['schema']
        assert 'tags_2' in result['schema']

        # Verify data integrity after flattening
        john_data = next((item for item in result['sample_data'] if item['user__name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['user__email'] == 'john@example.com'
        assert john_data['user__address__city'] == 'NYC'
        assert john_data['user__address__zip'] == '10001'
        assert john_data['tags_0'] == 'vip'
        assert john_data['tags_1'] == 'early-adopter'

        # Verify record without address.city has None
        bob_data = next((item for item in result['sample_data'] if item['user__name'] == 'Bob Johnson'), None)
        assert bob_data is not None
        assert bob_data['user__address__city'] is None
        assert bob_data['tags_0'] == 'standard'
        assert bob_data['tags_1'] == 'verified'
        assert bob_data['tags_2'] == 'active'

    def test_convert_jsonl_to_sqlite_schema_evolution(self, test_db, test_assets_dir):
        # Load test_events.jsonl which has schema evolution
        jsonl_file = test_assets_dir / "test_events.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "events_evolution"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify all records have 'amount' column (with None for records 1 and 2)
        assert 'amount' in result['schema']

        # Verify the schema was discovered from all lines, not just the first
        for record in result['sample_data']:
            assert 'amount' in record
            if record['event'] in ['login', 'logout']:
                assert record['amount'] is None
            elif record['event'] == 'purchase':
                assert record['amount'] == 99.99

    def test_convert_jsonl_to_sqlite_invalid_jsonl(self):
        # Test with invalid JSON line
        jsonl_data = b'{"id": 1, "name": "John"}\ninvalid json line\n{"id": 2, "name": "Jane"}'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "Error converting JSONL to SQLite" in str(exc_info.value)
        assert "Invalid JSON on line 2" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_empty_file(self):
        # Test with empty JSONL file
        jsonl_data = b''
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "Error converting JSONL to SQLite" in str(exc_info.value)
        assert "No valid JSON records found" in str(exc_info.value)