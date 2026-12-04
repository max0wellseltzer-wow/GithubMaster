set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
git add -A
git -c user.name=eval -c user.email=eval@example.invalid commit -qm base
echo "draft line" >> README.md
echo "notes" > notes.txt
