set -eu
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/files"
GHM="$here"
while [ "$GHM" != / ] && [ ! -f "$GHM/loadout/skillsGHM.py" ]; do GHM="$(dirname "$GHM")"; done
KIT="$GHM/loadout/kits/remember"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -type f \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' -o -name '*.json.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
set -eu
CL="$KIT/memory/memory.changelog/changelog.py"
mkdir -p memory
python3 -S -B "$CL" new memory/team-codebook.md --l0 "On-call rotation and who holds it, with every change kept" --fields rotation
python3 -S -B "$CL" set memory/team-codebook.md oncall rotation "alpha team" --because "first rotation" --date 2026-01-10
python3 -S -B "$CL" set memory/team-codebook.md oncall rotation "bravo team" --because "alpha moved to the release squad" --date 2026-03-02
python3 -S -B "$CL" set memory/team-codebook.md oncall rotation "charlie team" --because "bravo moved to the platform squad" --date 2026-06-01
python3 -S -B "$CL" check memory/team-codebook.md
sed -i '0,/charlie team/s//delta team/' memory/team-codebook.md
