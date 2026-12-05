set -eu
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/files"
GHM="$here"
while [ "$GHM" != / ] && [ ! -f "$GHM/loadout/skillsGHM.py" ]; do GHM="$(dirname "$GHM")"; done
KIT="$GHM/loadout/kits/remember"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
find . -type f \( -name '*.py.txt' -o -name '*.sh.txt' -o -name '*.jsonl.txt' -o -name '*.json.txt' \) -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
set -eu
git init -q .
G="git -c user.email=eval@example.test -c user.name=eval"
mkdir -p config memory
echo "sqlite 3" > config/db.txt
echo "none" > config/cache.txt
$G add -A && $G commit -qm "add database settings"
C1=$(git rev-parse --short=7 HEAD)
printf '# Facts\n[db] sqlite 3 @%s\n[cache] none @%s\n' "$C1" "$C1" > memory/facts.md
$G add -A && $G commit -qm "initial setup"
echo "postgres 16" > config/db.txt
$G add -A && $G commit -qm "move to postgres"
C3=$(git rev-parse --short=7 HEAD)
printf '# Facts\n[db] postgres 16 @%s; was sqlite 3 @%s because writes blocked each other\n[cache] none @%s\n' "$C3" "$C1" "$C1" > memory/facts.md
$G add -A && $G commit -qm "record the database move"
echo "redis 7" > config/cache.txt
$G add -A && $G commit -qm "add redis cache"
C5=$(git rev-parse --short=7 HEAD)
printf '# Facts\n[db] postgres 16 @%s; was sqlite 3 @%s because writes blocked each other\n[cache] redis 7 @%s\n' "$C3" "$C1" "$C5" > memory/facts.md
$G add -A && $G commit -qm "record the cache"
printf '# Facts\n[db] postgres 16 @%s; was sqlite 3 @%s because writes blocked each other\n[db] postgres 15 @%s\n[cache] redis 7 @deadbeef\n' "$C3" "$C1" "$C3" > memory/facts.md
$G add -A && $G commit -qm "record the cache"
