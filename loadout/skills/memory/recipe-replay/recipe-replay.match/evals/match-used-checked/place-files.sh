set -eu
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/files"
GHM="$here"
while [ "$GHM" != / ] && [ ! -f "$GHM/loadout/skillsGHM.py" ]; do GHM="$(dirname "$GHM")"; done
KIT="$GHM/loadout/kits/remember"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -type f \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' -o -name '*.json.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
set -eu
git init -q .
git -c user.email=eval@example.test -c user.name=eval add -A
git -c user.email=eval@example.test -c user.name=eval commit -qm fixture
cat > .git/ghm-recipes.jsonl <<'RECIPES_EOF'
{"t": "2026-10-02", "asked": "fix the csv parser crash on empty input in the csv reader", "edited": ["src/csvreader.py", "tests/test_csvreader.py"], "commands": [], "test": "python3 -m pytest -q tests/test_csvreader.py"}
RECIPES_EOF
