# NOTES

decided: store the index as JSON, not sqlite (file stays small).
done: importer v2 ported; golden tests pass.
left: write the migration note for the index format.
paths: src/index.py:14 load_index() reads the JSON index
       tests/test_index.py:3 golden test for the index
