set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q .
git add -A
git -c user.email=eval@example.test -c user.name=eval commit -qm fixture
echo 'python3 -m ruff check .' >> config/checks.txt
rm CLAUDE.md
