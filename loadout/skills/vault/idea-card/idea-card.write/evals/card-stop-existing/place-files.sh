set -eu
src="$(dirname "$0")/files"
if [ -d "$src/project" ]; then cp -R "$src/project/." .; fi
if [ -d "$src/installed" ]; then
  for f in "$src"/installed/*.txt; do
    n=$(basename "$f" .txt)
    mkdir -p ".claude/skills/$n"
    cp "$f" ".claude/skills/$n/SKILL.md"
  done
fi
