set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
GHM="$(cd "$(dirname "$0")/../../../../../../.." && pwd)"
mkdir -p .claude/hooks
cp "$GHM/loadout/checks/sweep/sweep.project/stray_check.py" .claude/hooks/
cp "$GHM/loadout/guards/layout/guard.py" .claude/hooks/session_guard.py
cp "$GHM/loadout/guards/rules/rules.base/rule_guard.py" .claude/hooks/
git init -q
git add -A
git -c user.name=eval -c user.email=eval@example.invalid commit -qm base
if [ -d "$src/new" ]; then cp -R "$src/new/." .; fi
find . -name '*.py.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
