---
name: columnar-exactness-roundtrip
description: Round-trips a packed Parquet file back to the source CSV and checks every cell for exact equality, including leading zeros and long decimals. Use this whenever a packed file is used in place of the original.
---

# columnar-exactness-roundtrip

1. Read the typing rules with `grep -n -i -E "dtype|str|zero|decimal" tv-harvest/harvest/columnar.py`, which prints each line that decides how cells are typed.
2. Unpack a packed file and compare it to the source CSV as text, cell by cell.
3. Print each mismatching cell with its row and column.
4. Count zero mismatches only after the check catches one planted change in a temporary copy.

Parents: declared-count (counts must match) x brittle-test-audit-not-parent-placeholder x VERIFY-second-independent-route

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
