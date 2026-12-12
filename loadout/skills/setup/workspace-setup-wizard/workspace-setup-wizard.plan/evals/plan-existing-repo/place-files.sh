set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
(cd shop && git init -q -b main && git add -A && git -c user.name=eval -c user.email=eval@example.invalid commit -qm fixture)
