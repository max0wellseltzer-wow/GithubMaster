set -eu
d=memory/decisions/2026
mkdir -p "$d" memory/drafts/2026 handoffs
note() { printf -- '---\ntype: decisions\ndate: %s\n%s---\n# %s\n\nbody\n' "$1" "$3" "$2" > "$d/$1_$4.md"; }
note 2026-12-14_1855 "PRs open ready, and merge after the readiness check" "" prs
note 2026-12-18_0157 "Merge it yourself when Max asked and you recommend it" "replaces: $d/2026-12-14_1855_prs.md
" merge-yourself
note 2026-12-18_1212 "Merge before CI when recommending an immediate merge" "replaces: $d/2026-12-14_1855_prs.md
" merge-before-ci
printf -- '---\ntype: drafts\nwaiting_on: max\nquestion: make keel the default preset for new folders?\nanswer:\n---\n# keel default\n' > memory/drafts/2026/2026-12-18_2121_keel-ask.md
printf -- '---\ndate: 2026-12-18\n---\n# Handoff: parser fixed, docs left\n' > handoffs/2026-12-18_2110_parser_handoff.md
git init -q
git add .
git -c user.email=fixture@example.invalid -c user.name=fixture commit -q -m fixture
