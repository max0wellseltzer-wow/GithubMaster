set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
git add -A
git -c user.email=fixture@example.invalid -c user.name=fixture commit -q --allow-empty -m fixture
python3 -B "$(cd "$(dirname "$0")/../../../../../../.." && pwd)/loadout/kits/remember/shutdown/shutdown.stub/install.py" "$(pwd)" >/dev/null
echo "$HOME/.claude/projects/none/7781a2c4-0b1e-4c7e-9a10-3f2d5e6a8b11.jsonl" > transcript-path.txt
