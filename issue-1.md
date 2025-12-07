Title: Jsonl Support

Add support uploading jsonl files.

Be sure to look through entire jsonl first to get all possible fields. Use std lib - no new libraries outside of what we have.

One jsonl files will generate one new table just like our current csv and json uploads

Concat nested fields and any possible nested lists with\_\_store as updatable delimiter in a constants file.

Use \_0 to denote list items (use delimiter and specify by index)

Update UI to let users know they can upload jsonl files as well then inside the codebase in the test dir create a couple jsonl file we can use to test uploads.
