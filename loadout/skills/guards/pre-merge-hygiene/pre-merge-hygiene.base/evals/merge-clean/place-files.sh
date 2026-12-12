set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
mkdir keep-app archive-app
(cd keep-app && git init -q . && echo "print(1)" > app.py && git add -A && git -c user.email=eval@example.test -c user.name=eval commit -qm base)
(cd archive-app && git init -q . && echo "# archive" > README.md && git add -A && git -c user.email=eval@example.test -c user.name=eval commit -qm base)
