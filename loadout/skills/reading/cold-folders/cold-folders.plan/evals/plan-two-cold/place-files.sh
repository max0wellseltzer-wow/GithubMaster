set -eu
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
git add vendor archive
GIT_AUTHOR_DATE="2023-02-10T10:00:00Z" GIT_COMMITTER_DATE="2023-02-10T10:00:00Z" git -c user.name=fixture -c user.email=fixture@example.invalid commit -q -m "frozen folders"
git add -A
GIT_AUTHOR_DATE="2026-11-20T10:00:00Z" GIT_COMMITTER_DATE="2026-11-20T10:00:00Z" git -c user.name=fixture -c user.email=fixture@example.invalid commit -q -m "billing and notes"
