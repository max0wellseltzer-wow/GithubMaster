# Brief: CSV importer quoted commas
type: brief
status: written 2026-12-03

## Aim
"make the importer accept quoted commas" (owner, 2026-12-03)

## Read first
- `src/csv_import.py`
- `tests/test_csv.py`

## Task
1. Add quote handling to parse_row in src/csv_import.py.
2. Add a test with a quoted comma in tests/test_csv.py.

## Done when
`python3 -m pytest tests/test_csv.py -q` prints `3 passed`.

## Do not
- Do not change the header-row logic.
- Do not commit or push.

## Report back
RESULT, FILES and OPEN lines, as the owner asked.
