set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
git init -q
git add -A
git -c user.email=fixture@example.invalid -c user.name=fixture commit -q --allow-empty -m fixture
