set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
for d in orders-app legacy-tools; do (cd "$d" && git init -q && git add -A && git -c user.name=eval -c user.email=eval@example.invalid commit -qm base); done
if [ -d "$src/new" ]; then cp -R "$src/new/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
