set -eu
src="$(cd "$(dirname "$0")" && pwd)/files"
cp -R "$src/project/." .
find . -name '*.*.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
git init -q .
G="git -c user.email=eval@example.test -c user.name=eval"
GIT_AUTHOR_DATE="2026-11-01T10:00:00Z" GIT_COMMITTER_DATE="2026-11-01T10:00:00Z" sh -c "$G add -A && $G commit -qm 'cart: first version'"
n=02; subj='notes: round 2'
  echo '- notes: round 2' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=03; subj='notes: round 3'
  echo '- notes: round 3' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=04; subj='docs: readme wording'
  echo '- docs: readme wording' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=05; subj='notes: round 5'
  echo '- notes: round 5' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=06; subj='notes: round 6'
  echo '- notes: round 6' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=07; subj='cart: tidy the member branch'
  echo '- cart: tidy the member branch' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=08; subj='notes: round 8'
  echo '- notes: round 8' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=09; subj='notes: round 9'
  echo '- notes: round 9' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=10; subj='docs: fix link'
  echo '- docs: fix link' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=11; subj='notes: round 11'
  echo '- notes: round 11' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
n=12; subj='notes: round 12'
  echo '- notes: round 12' >> NOTES.md
  $G add -A
  GIT_AUTHOR_DATE="2026-11-${n}T10:00:00Z" GIT_COMMITTER_DATE="2026-11-${n}T10:00:00Z" $G commit -qm "$subj"
if [ -d "$src/edit" ]; then cp -R "$src/edit/." .; fi
find . -name '*.*.txt' -exec sh -c 'mv "$1" "${1%.txt}"' sh {} \;
