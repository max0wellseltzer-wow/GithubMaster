set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
git add -A
git -c user.email=fixture@example.invalid -c user.name=fixture commit -q --allow-empty -m fixture
ROOT="$(cd "$(dirname "$0")/../../../../../../.." && pwd)"
ROOT="$(cd "$(dirname "$0")/../../../../../../.." && pwd)"
python3 -S -B "$ROOT/loadout/skills/carry/traps-ledger/traps.py" add "force-pushed main on the shared repo to fix history" "reverted two hours of teammates' work" "never push to main; open a branch and a PR"
ROOT="$(cd "$(dirname "$0")/../../../../../../.." && pwd)"
python3 -S -B "$ROOT/loadout/skills/carry/traps-ledger/traps.py" add "ran the migration twice on the shared db" "half a day to repair rows by hand" "migrations must check the lock row before they run"
ROOT="$(cd "$(dirname "$0")/../../../../../../.." && pwd)"
python3 -S -B "$ROOT/loadout/skills/carry/traps-ledger/traps.py" add "pinned numpy in the wrong file" "CI red for a day" "pins live only in requirements.lock"
