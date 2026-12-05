set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q
git add -A
git -c user.email=fixture@example.invalid -c user.name=fixture commit -q --allow-empty -m fixture
printf "\n# quoted commas: wip\n" >> src/csv_import.py
mkdir -p "$HOME/.claude/projects/$(pwd -P | sed 's/[^A-Za-z0-9]/-/g')"
printf '%s' '{"type":"user","message":{"role":"user","content":"make the importer accept quoted commas"},"timestamp":"2026-12-03T17:00:00Z"}
{"type":"assistant","message":{"role":"assistant","content":[{"type":"tool_use","name":"Edit","input":{"file_path":"src/csv_import.py","old_string":"a","new_string":"b"}}]},"timestamp":"2026-12-03T17:10:00Z"}
{"type":"assistant","message":{"role":"assistant","content":[{"type":"text","text":"Quoted commas are handled now; the test passes."}]},"timestamp":"2026-12-03T17:20:00Z"}
' > "$HOME/.claude/projects/$(pwd -P | sed 's/[^A-Za-z0-9]/-/g')/ses-packet.jsonl"
