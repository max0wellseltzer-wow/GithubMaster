set -eu
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/files"
GHM="$here"
while [ "$GHM" != / ] && [ ! -f "$GHM/loadout/skillsGHM.py" ]; do GHM="$(dirname "$GHM")"; done
KIT="$GHM/loadout/kits/remember"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -type f \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' -o -name '*.json.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
set -eu
mkdir -p memory
python3 -S -B "$KIT/memory/memory.changelog/changelog.py" new memory/service-codebook.md --l0 "Upload and database settings, with every change kept" --fields value
python3 -S -B "$KIT/memory/memory.changelog/changelog.py" set memory/service-codebook.md upload.retry value 3 --because "vendor default" --date 2026-02-01
python3 -S -B "$KIT/memory/memory.changelog/changelog.py" set memory/service-codebook.md upload.timeout value 30 --because "first setting" --date 2026-02-01
python3 -S -B "$KIT/memory/memory.changelog/changelog.py" set memory/service-codebook.md db.pool value 10 --because "reports ran out of connections" --date 2026-11-02
python3 -S -B "$KIT/memory/memory.changelog/changelog.py" check memory/service-codebook.md
