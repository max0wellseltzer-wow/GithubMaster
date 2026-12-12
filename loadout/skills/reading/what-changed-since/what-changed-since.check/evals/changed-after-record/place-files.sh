set -eu
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
python3 -S -B "$(git -C "$here" rev-parse --show-toplevel)/loadout/kits/find/index/index.hash/digests.py" mark nightly-index --repo .
printf "\n# fee table added later\n" >> billing/tax.py
mkdir -p billing && cp "$here/files/after/billing/fees.py.txt" billing/fees.py.txt && mv billing/fees.py.txt billing/fees.py
mv tests/test_invoice.py ../test_invoice.moved
