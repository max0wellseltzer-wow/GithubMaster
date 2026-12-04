set -eu
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/files"
GHM="$here"
while [ "$GHM" != / ] && [ ! -f "$GHM/loadout/skillsGHM.py" ]; do GHM="$(dirname "$GHM")"; done
KIT="$GHM/loadout/kits/remember"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -type f \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' -o -name '*.json.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
set -eu
mkdir -p .claude/state
cat > .claude/state/rejected.jsonl <<'LEDGER_EOF'
{"t": 1794128400, "idea": "cache sessions in Redis", "why": "needs a server we do not run; the team said no on 2026-11-08"}
{"t": 1795942800, "idea": "switch the exporter to Parquet", "why": "the consumers only read CSV"}
{"t": 1796288400, "idea": "vendor the csv library", "why": "the standard csv module is enough"}
LEDGER_EOF
