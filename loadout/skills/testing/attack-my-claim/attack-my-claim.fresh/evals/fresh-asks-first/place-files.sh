set -eu
src="$(cd "$(dirname "$0")" && pwd)/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.*.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q .
G="git -c user.email=eval@example.test -c user.name=eval"
$G add -A
$G commit -qm fixture
if [ -d "$src/edit" ]; then cp -R "$src/edit/." .; fi
find . -name '*.*.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
