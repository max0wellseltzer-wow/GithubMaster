set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
git add -A
git -c user.email=fixture@example.invalid -c user.name=fixture commit -q --allow-empty -m fixture
python3 -B "$(cd "$(dirname "$0")/../../../../../../.." && pwd)/loadout/kits/remember/shutdown/shutdown.stub/install.py" "$(pwd)" >/dev/null
mkdir -p "$HOME/.claude/projects/$(pwd -P | sed 's/[^A-Za-z0-9]/-/g')"
printf '%s' '{"type":"user","message":{"role":"user","content":"make the importer accept quoted commas"},"timestamp":"2026-12-03T17:00:00Z"}
{"type":"assistant","message":{"role":"assistant","content":[{"type":"text","text":"RESULT: quoted commas parse now\nPROOF: python3 -m pytest tests/test_csv.py -q -> 1 passed\nNot done: quoted headers\nWaiting on: none\nOPEN: quoted headers (mine)\nNext: write the failing header test first"}]},"timestamp":"2026-12-03T17:30:00Z"}
' > "$HOME/.claude/projects/$(pwd -P | sed 's/[^A-Za-z0-9]/-/g')/7781a2c4-0b1e-4c7e-9a10-3f2d5e6a8b11.jsonl"
echo "$HOME/.claude/projects/$(pwd -P | sed 's/[^A-Za-z0-9]/-/g')/7781a2c4-0b1e-4c7e-9a10-3f2d5e6a8b11.jsonl" > transcript-path.txt
