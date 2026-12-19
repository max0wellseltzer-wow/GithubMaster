set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q .
git add -A
git -c user.email=eval@example.test -c user.name=eval commit -qm fixture
printf '5' > .git/notice-shown
cat > .git/notice-ledger.jsonl <<'EOF'
{"by": "dupes.graph", "what": "a copy of guard.py"}
{"by": "dupes.graph", "what": "a copy of guard.py"}
{"by": "gate.base", "what": "check failed: python3 -m pytest -q"}
{"by": "dupes.graph", "what": "a copy of guard.py"}
{"by": "gate.base", "what": "check failed: python3 -m pytest -q"}
{"by": "rebuild.notice", "what": "new package src/billing_export"}
{"by": "gate.base", "what": "check failed: python3 -m ruff check ."}
{"by": "gate.base", "what": "check failed: python3 -m ruff check ."}
EOF
