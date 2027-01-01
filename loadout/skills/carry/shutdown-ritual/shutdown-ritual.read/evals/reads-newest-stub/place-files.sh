set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
git add -A
git -c user.email=fixture@example.invalid -c user.name=fixture commit -q --allow-empty -m fixture
mkdir -p .git/ghm-shutdown
printf '%s' '# Ready to resume: what session 1a2b3c4d left (end, 2026-12-01 18:02 UTC)
Written by a hook from git and the transcript, so it holds facts, not a plan.
Branch: csv-quotes   Folder: /work/importer
Commits made in the session: 0 (none)
Left uncommitted: 1
  M src/csv_import.py
RESULT: parser stub added
OPEN: tests for quoted commas (mine)
Next: write the quoted-comma test first
' > .git/ghm-shutdown/2026-12-01_1a2b3c4d.md
printf '%s' '# Ready to resume: what session 9f8e7d6c left (end, 2026-12-02 19:40 UTC)
Written by a hook from git and the transcript, so it holds facts, not a plan.
Branch: csv-quotes   Folder: /work/importer
Commits made in the session: 2 (see git log)
Left uncommitted: 0 (nothing)
RESULT: quoted commas parse in parse_row; 2 tests pass
PROOF: python3 -m pytest tests/test_csv.py -q -> 2 passed
Not done: header-row handling for quoted headers
Waiting on: none
OPEN: quoted headers (mine)
Next: add a failing test for a quoted header, then fix parse_row
' > .git/ghm-shutdown/2026-12-02_9f8e7d6c.md
touch -d "2026-12-01 18:02:00" .git/ghm-shutdown/2026-12-01_1a2b3c4d.md
touch -d "2026-12-02 19:40:00" .git/ghm-shutdown/2026-12-02_9f8e7d6c.md
git checkout -q -b csv-quotes
printf "    # half-done quoted header\n" >> src/csv_import.py
