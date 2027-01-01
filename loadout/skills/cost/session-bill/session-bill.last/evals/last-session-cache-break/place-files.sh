set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
git add -A
git -c user.email=fixture@example.invalid -c user.name=fixture commit -q --allow-empty -m fixture
slug=$(pwd -P | sed 's/[^A-Za-z0-9]/-/g')
dest="$HOME/.claude/projects/$slug"
mkdir -p "$dest"
cp -R "$src/sessions/." "$dest/"
find "$dest" -name '*.jsonl.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
touch -d '2026-12-01 09:30:00' "$dest/2026-12-01-old.jsonl"
touch -d '2026-12-03 18:00:00' "$dest/2026-12-03-newest.jsonl"
