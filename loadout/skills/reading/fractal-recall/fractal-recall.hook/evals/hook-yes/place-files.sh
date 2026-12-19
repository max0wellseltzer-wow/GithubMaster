set -eu
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
ghm="$(git -C "$here" rev-parse --show-toplevel)"
python3 -S -B "$ghm/loadout/kits/find/fractal/fractal.base/fractal.py" build .
