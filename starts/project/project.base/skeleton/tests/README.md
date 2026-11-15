# tests — the check, the plants that test the check, and the register

| file | does |
|---|---|
| `test_PROJNAME.py` | the check: prints `PROJUPPER TESTS PASS`, or each failure and exit 1 |
| `plants.py` | copies the code and tests to a temp folder, plants one bug at a time, and requires the check to go red |
| `tests.json` | the register: each test, its command, what it must print, and why it exists |
