set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
mkdir keep-app archive-app
(cd keep-app && git init -q . && echo "print(1)" > app.py && git add -A && git -c user.email=eval@example.test -c user.name=eval commit -qm base && echo "print(2)" > app.py && git -c user.email=eval@example.test -c user.name=eval stash push -q -m "wip pricing" && git checkout -q -b old-try && echo x > notes.txt && git add -A && git -c user.email=eval@example.test -c user.name=eval commit -qm "try" && git checkout -q -)
(cd archive-app && git init -q . && echo "# archive" > README.md && git add -A && git -c user.email=eval@example.test -c user.name=eval commit -qm base)
