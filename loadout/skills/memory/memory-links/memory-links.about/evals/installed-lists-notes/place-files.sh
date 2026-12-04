set -eu
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/files"
GHM="$here"
while [ "$GHM" != / ] && [ ! -f "$GHM/loadout/skillsGHM.py" ]; do GHM="$(dirname "$GHM")"; done
KIT="$GHM/loadout/kits/remember"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -type f \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' -o -name '*.json.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
set -eu
MEM="$KIT/memory/memory.base/install.py"
GRAPH="$KIT/memory/memory.graph/install.py"
python3 -S -B "$MEM" "$PWD" >/dev/null
python3 -S -B .claude/hooks/memory.py add decisions "Invoice totals round per line" --body "Round each line to cents before summing, so the total matches the printed lines." --source src/billing/invoice.py >/dev/null
python3 -S -B .claude/hooks/memory.py add decisions "Export keeps the column order" --body "The finance import reads columns by position; never reorder them." --source src/export.py >/dev/null
python3 -S -B .claude/hooks/memory.py add failures "Invoice rounding broke the 2025 audit" --body "Totals were summed before rounding; the audit found a one-cent gap per invoice." --source src/billing/invoice.py >/dev/null
python3 -S -B "$GRAPH" "$PWD" >/dev/null
