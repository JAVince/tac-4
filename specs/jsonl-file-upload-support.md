# Feature: JSONL File Upload Support

## Feature Description
Add support for uploading JSONL (JSON Lines) files to the Natural Language SQL Interface application. JSONL files contain one JSON object per line, making them efficient for streaming large datasets. This feature will parse JSONL files, flatten nested structures using configurable delimiters, scan the entire file to discover all possible fields (handling schema evolution), and create a single SQLite table just like existing CSV and JSON uploads.

## User Story
As a data analyst
I want to upload JSONL files containing potentially nested and evolving data structures
So that I can query line-delimited JSON data using natural language without manually transforming it first

## Problem Statement
Currently, the application only supports CSV and JSON file uploads. However, JSONL (JSON Lines) is a widely-used format for streaming data, logs, and large datasets where each line is a valid JSON object. Users cannot analyze JSONL files without first converting them to CSV or JSON array format. Additionally, JSONL files often contain:
- Nested objects that need flattening for SQL table representation
- Nested arrays that require special handling with index notation
- Schema evolution where different lines may have different fields
- Large files that benefit from line-by-line processing

## Solution Statement
Implement JSONL file upload support by:
1. Creating a new `convert_jsonl_to_sqlite()` function that processes JSONL files line-by-line
2. Performing a full file scan to discover all possible fields across all records (handling schema evolution)
3. Flattening nested objects using a configurable delimiter (default: `__`) stored in a constants file
4. Handling nested lists by concatenating with index notation using `_0`, `_1`, etc. format
5. Updating the server endpoint to accept `.jsonl` files
6. Updating the UI to indicate JSONL support to users
7. Creating comprehensive test JSONL files with nested structures, arrays, and schema variations
8. Ensuring security validation and proper error handling throughout

## Relevant Files
Use these files to implement the feature:

### Core Backend Files
- **`app/server/core/file_processor.py`** - Contains `convert_csv_to_sqlite()` and `convert_json_to_sqlite()` functions. Add new `convert_jsonl_to_sqlite()` function here following existing patterns.

- **`app/server/server.py`** - Contains `/api/upload` endpoint (lines 72-109). Update to accept `.jsonl` file extension and route to new converter function.

- **`app/server/core/sql_security.py`** - Provides security validation functions. Ensure JSONL processing uses proper identifier validation.

### Frontend Files
- **`app/client/src/main.ts`** - Contains upload modal and file handling logic. Update UI text to mention JSONL support (line 8 mentions ".csv and .json").

### Testing Files
- **`app/server/tests/core/test_file_processor.py`** - Contains tests for CSV and JSON converters. Add comprehensive tests for JSONL converter.

- **`app/server/tests/assets/`** - Directory containing test files (test_users.csv, test_products.json, etc.). Create new JSONL test files here.

### New Files

- **`app/server/core/constants.py`** - New file to store configurable constants including:
  - `NESTED_FIELD_DELIMITER = "__"` - Delimiter for flattening nested objects
  - `ARRAY_INDEX_DELIMITER = "_"` - Delimiter for array index notation
  - Other reusable constants for the application

## Implementation Plan

### Phase 1: Foundation
Create the constants file and helper functions needed for JSONL processing:
- Create `app/server/core/constants.py` with delimiter constants
- Design the flattening algorithm for nested objects and arrays
- Plan the two-pass approach: first pass to discover schema, second pass to populate data

### Phase 2: Core Implementation
Implement the JSONL converter function:
- Create `convert_jsonl_to_sqlite()` in `file_processor.py`
- Implement full file scanning to discover all fields across all records
- Implement nested object flattening using `__` delimiter
- Implement nested array handling with index notation (`_0`, `_1`, etc.)
- Ensure proper column name cleaning and validation
- Return consistent response structure matching existing converters

### Phase 3: Integration
Integrate JSONL support throughout the application:
- Update server endpoint to accept `.jsonl` files
- Update frontend UI to indicate JSONL support
- Create comprehensive test files covering various JSONL scenarios
- Write thorough unit tests
- Update documentation as needed

## Step by Step Tasks

### Step 1: Create Constants File
- Create `app/server/core/constants.py` with the following constants:
  - `NESTED_FIELD_DELIMITER = "__"` for flattening nested objects (e.g., `user__address__city`)
  - `ARRAY_INDEX_DELIMITER = "_"` for array indices (e.g., `tags_0`, `tags_1`)
- Document the purpose of each constant with clear comments
- Import this file in `file_processor.py` for use in JSONL processing

### Step 2: Design and Implement Flattening Logic
- Create helper function `flatten_json_record(obj: Dict[str, Any], parent_key: str = "") -> Dict[str, Any]` in `file_processor.py`
- Handle nested dictionaries by recursively flattening with `__` delimiter
- Handle nested lists by creating separate columns for each index with `_N` notation
- Handle primitive values (strings, numbers, booleans, null) as-is
- Ensure the function is well-documented and handles edge cases (empty objects, null values, mixed types)

### Step 3: Implement Schema Discovery
- Create helper function `discover_jsonl_schema(jsonl_content: bytes) -> set` that:
  - Reads through entire JSONL file line by line
  - Parses each line as JSON
  - Flattens each record to discover all possible field names
  - Collects all unique field names in a set
  - Handles malformed lines gracefully with error reporting
- This ensures we capture all fields even if schema evolves throughout the file

### Step 4: Implement JSONL to SQLite Converter
- Create `convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]` in `file_processor.py`
- Sanitize table name using existing `sanitize_table_name()` function
- First pass: Call `discover_jsonl_schema()` to get all possible columns
- Second pass: Process each line, flatten it, and ensure all discovered columns are present (fill missing with None)
- Create pandas DataFrame from flattened records
- Clean column names (lowercase, replace spaces/dashes with underscores)
- Write DataFrame to SQLite using existing patterns
- Return schema, row count, and sample data matching existing converter format
- Include comprehensive error handling with descriptive messages

### Step 5: Add Unit Tests for Flattening Logic
- Add test in `test_file_processor.py` for `flatten_json_record()`:
  - Test simple nested object: `{"user": {"name": "John", "age": 30}}` → `{"user__name": "John", "user__age": 30}`
  - Test nested array: `{"tags": ["python", "api"]}` → `{"tags_0": "python", "tags_1": "api"}`
  - Test deeply nested structure: `{"a": {"b": {"c": 1}}}` → `{"a__b__c": 1}`
  - Test mixed nesting: objects containing arrays containing objects
  - Test edge cases: empty objects, empty arrays, null values

### Step 6: Create JSONL Test Files
- Create `app/server/tests/assets/test_events.jsonl` with simple records:
  ```jsonl
  {"id": 1, "event": "login", "user": "john", "timestamp": "2024-01-01T10:00:00"}
  {"id": 2, "event": "logout", "user": "jane", "timestamp": "2024-01-01T11:00:00"}
  {"id": 3, "event": "purchase", "user": "john", "timestamp": "2024-01-01T12:00:00", "amount": 99.99}
  ```
  Note: Line 3 has an extra field `amount` to test schema evolution

- Create `app/server/tests/assets/test_nested.jsonl` with nested structures:
  ```jsonl
  {"id": 1, "user": {"name": "John Doe", "email": "john@example.com", "address": {"city": "NYC", "zip": "10001"}}, "tags": ["vip", "early-adopter"]}
  {"id": 2, "user": {"name": "Jane Smith", "email": "jane@example.com", "address": {"city": "LA", "zip": "90001"}}, "tags": ["new"]}
  {"id": 3, "user": {"name": "Bob Johnson", "email": "bob@example.com"}, "tags": ["standard", "verified", "active"]}
  ```
  Note: Different nesting depths and array lengths to test robustness

### Step 7: Add Unit Tests for JSONL Converter
- Add test `test_convert_jsonl_to_sqlite_success()` in `test_file_processor.py`:
  - Load `test_events.jsonl`
  - Verify table name, schema, row count (3 rows)
  - Verify sample data contains expected records
  - Verify schema includes all fields including `amount` from line 3

- Add test `test_convert_jsonl_to_sqlite_with_nested_structures()`:
  - Load `test_nested.jsonl`
  - Verify flattened columns exist: `user__name`, `user__email`, `user__address__city`, `user__address__zip`
  - Verify array columns: `tags_0`, `tags_1`, `tags_2`
  - Verify data integrity after flattening

- Add test `test_convert_jsonl_to_sqlite_schema_evolution()`:
  - Load `test_events.jsonl`
  - Verify all records have `amount` column (with None for records 1 and 2)
  - Verify the schema was discovered from all lines, not just the first

- Add test `test_convert_jsonl_to_sqlite_invalid_jsonl()`:
  - Test with invalid JSON line
  - Verify appropriate error message

- Add test `test_convert_jsonl_to_sqlite_empty_file()`:
  - Test with empty JSONL file
  - Verify appropriate error handling

### Step 8: Update Server Endpoint
- Modify `/api/upload` endpoint in `app/server/server.py` (line 77-78):
  - Change file extension validation from `('.csv', '.json')` to `('.csv', '.json', '.jsonl')`
  - Add conditional routing for JSONL files (line 87-90):
    ```python
    if file.filename.endswith('.csv'):
        result = convert_csv_to_sqlite(content, table_name)
    elif file.filename.endswith('.jsonl'):
        result = convert_jsonl_to_sqlite(content, table_name)
    else:
        result = convert_json_to_sqlite(content, table_name)
    ```
- Ensure import statement includes `convert_jsonl_to_sqlite` (line 40)

### Step 9: Update Frontend UI
- Update `app/client/src/main.ts` to reflect JSONL support in user-facing text:
  - Update README.md line 8: Change "Drag-and-drop file upload (.csv and .json)" to "Drag-and-drop file upload (.csv, .json, and .jsonl)"
  - Update any help text or tooltips in the upload modal to mention JSONL support
  - No changes needed to actual file handling logic (it already accepts any file type the backend supports)

### Step 10: Integration Testing with Real JSONL Files
- Manually test the feature end-to-end:
  - Start the server and client
  - Upload `test_events.jsonl` via the UI
  - Verify table is created successfully
  - Query the table to verify data integrity
  - Upload `test_nested.jsonl` via the UI
  - Verify nested structures are properly flattened
  - Verify array elements are accessible with index notation
  - Test with malformed JSONL to verify error handling

### Step 11: Run All Validation Commands
- Execute all validation commands listed below to ensure:
  - All tests pass with zero regressions
  - The feature works end-to-end
  - No security vulnerabilities introduced
  - Code follows existing patterns and conventions

## Testing Strategy

### Unit Tests
- **Flattening Logic Tests**: Verify nested objects and arrays are correctly flattened with proper delimiters
- **Schema Discovery Tests**: Verify all fields are discovered across entire JSONL file
- **Converter Tests**: Verify JSONL files are correctly parsed and converted to SQLite tables
- **Error Handling Tests**: Verify invalid JSONL, malformed lines, and empty files are handled gracefully

### Integration Tests
- **End-to-End Upload Tests**: Upload JSONL files through the API and verify table creation
- **Query Tests**: Verify flattened columns can be queried using natural language
- **Security Tests**: Verify JSONL processing respects SQL injection protections

### Edge Cases
- **Empty JSONL file**: Should return appropriate error
- **Single line JSONL**: Should create table with one row
- **JSONL with schema evolution**: Fields appearing in later lines should be discovered
- **JSONL with inconsistent nesting**: Different nesting depths across records
- **JSONL with varying array lengths**: Arrays with different lengths should create columns for max length
- **JSONL with special characters in keys**: Should be sanitized properly
- **JSONL with null values**: Should be handled as None in database
- **Very deeply nested structures**: Should flatten correctly without errors
- **Large JSONL files**: Should process efficiently line-by-line
- **Mixed data types in same field**: Should handle type coercion appropriately
- **Malformed JSON lines**: Should report which line failed and continue or fail gracefully

## Acceptance Criteria
- [ ] Users can upload `.jsonl` files through the UI
- [ ] JSONL files are processed line-by-line efficiently
- [ ] All fields across all records are discovered (schema evolution support)
- [ ] Nested objects are flattened using `__` delimiter (e.g., `user__name`)
- [ ] Nested arrays are flattened with index notation (e.g., `tags_0`, `tags_1`)
- [ ] Delimiter constants are stored in `app/server/core/constants.py` and are easily updatable
- [ ] One JSONL file creates one table, just like CSV and JSON
- [ ] Upload response includes table name, schema, row count, and sample data
- [ ] UI clearly indicates JSONL is a supported format
- [ ] Comprehensive unit tests cover all scenarios including edge cases
- [ ] Test JSONL files exist in `tests/assets/` directory
- [ ] All existing tests continue to pass (zero regressions)
- [ ] Security validation is applied to table/column names
- [ ] Error messages are clear and helpful for invalid JSONL files
- [ ] Documentation in README.md reflects JSONL support

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest tests/core/test_file_processor.py -v` - Run file processor tests specifically to validate JSONL converter
- `cd app/server && uv run pytest -v` - Run all server tests to validate zero regressions
- `cd app/server && uv run pytest tests/test_sql_injection.py -v` - Verify security tests still pass
- `cd app/server && uv run python -c "from core.constants import NESTED_FIELD_DELIMITER, ARRAY_INDEX_DELIMITER; print(f'Delimiters: {NESTED_FIELD_DELIMITER}, {ARRAY_INDEX_DELIMITER}')"` - Verify constants are accessible
- `./scripts/start.sh` - Start both server and client, then manually test JSONL upload through UI

## Notes

### Implementation Considerations
- Use Python's standard library `json` module (no new dependencies)
- Follow existing patterns from `convert_csv_to_sqlite()` and `convert_json_to_sqlite()`
- Reuse existing security validation from `sql_security.py`
- Use pandas DataFrame for consistency with existing converters

### Performance Considerations
- JSONL files are processed line-by-line, so memory usage is bounded
- Two-pass approach (schema discovery + data loading) may seem inefficient but is necessary for schema evolution
- For very large files, consider adding a progress indicator in future iterations

### Future Enhancements (Out of Scope)
- Configurable max array index depth (currently unbounded)
- Option to skip schema discovery and use only first record's schema
- Streaming upload for very large JSONL files
- Custom delimiter configuration per upload via UI
- Automatic type inference and constraints for columns

### Schema Evolution Example
If a JSONL file contains:
```jsonl
{"id": 1, "name": "Alice"}
{"id": 2, "name": "Bob", "age": 30}
```
The resulting table should have columns: `id`, `name`, `age` (with None for Alice's age).

### Nested Structure Example
If a JSONL file contains:
```jsonl
{"user": {"name": "Alice", "address": {"city": "NYC"}}, "tags": ["a", "b"]}
```
The resulting columns should be: `user__name`, `user__address__city`, `tags_0`, `tags_1`.
