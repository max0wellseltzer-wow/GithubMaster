set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
git add -A
git -c user.email=fixture@example.invalid -c user.name=fixture commit -q --allow-empty -m fixture
ROOT="$(cd "$(dirname "$0")/../../../../../../.." && pwd)"
R=$(pwd)
printf "v1 change\n" >> src/parser.py
python3 -S -B -c "import sys; sys.path.insert(0, '$ROOT/loadout/kits/remember/savepoint/savepoint.prompt'); from pathlib import Path; import save_point as s; print(s.take(Path('.'), 'first prompt: fix the parser'))"
printf "v2 change\n" >> src/parser.py
rm config/settings.ini
python3 -S -B -c "import sys; sys.path.insert(0, '$ROOT/loadout/kits/remember/savepoint/savepoint.prompt'); from pathlib import Path; import save_point as s; print(s.take(Path('.'), 'second prompt: tidy the parser'))"
printf "v3 mess\n" >> src/parser.py
