---
name: Rules Card
purpose: projects
when: The rules for plan work
source: C:/Autotrade/plans/RULES_CARD.md
---
# RULES CARD v3 (2026-10-31): required context, short on purpose (Max, 2026-10-31)

Which plan is used for what: `PLANS_IN_USE.md` (root). The build plan is `plans/PLANactive.md`: change it, never add a new
top-level plan or a new RESTART version, and read it by slice. Required context is this card, the newest
`plans/RESTART_*.md` and the capsule it names (`capsule:` line, plus any `also:` file). Everything else is reference,
looked up by id. Root CLAUDE.md's "Limits that hold" bind; DECISIONS.md wins over both. Proofs are suggestions, never
gates (Max, 2026-10-19): `python plans/required_context_check.py set <session>` prints REQUIRED_SET_COMPLETE.

## Never
- From the cloud: write main or C:\Autotrade, push tv-blend master, force-push (push a new branch name), commit
  maxwellsPersonalnotes/. tv-core, tv-tests and main change only through a `wip/<session>/<item>` branch plus a #41
  post; the PC pen holder lands it (D44).
- Weaken, remove or rename a test; mark a step DONE by hand; edit an append-only file (DECISIONS.md, errata.md,
  progress.txt, *.chain.jsonl, the plan): a correction is a new entry.
- Use a public data source before its terms are read (D71).
- Name a model in a commit subject or body (AN519); the harness's trailer is the only place.
- Add files by anything but their name; commit to the root before `python3 tools/secretscan.py <files>` prints
  `0 possible secret(s)`.

## Work
- One writer per shared branch: `python -m fleet claim <item> --keys <repo@branch> --holder <session> --wt <claims
  clone>`; `CLAIMED_BY` means pick other work. A new D or E number: `python tools/claimed_numbers.py --next` after
  `git fetch`, then claim it on #41; a row on main is never edited.
- Look up, do not read whole: `wc -c` first, then Read with offset/limit; `grep -n`; `git show origin/main:<path>`;
  only the tail of logs. A wide question goes to one Explore agent that returns file:line cites.
- Write the expected result down before every check and report it beside the actual one. Done = checks passed and
  recorded, never prose. Red after 2 fix attempts: REFUSED with evidence, post it, move on.
- Hand off at a step boundary (about 3 steps): commit and push; `python plans/handoff.py preflight <each repo dir>`
  prints HANDOFF_READY; write a NEW `plans/RESTART_<date>_v<n+1>.md` (never edit an old one: prompt under 3 KB,
  `- head: <repo> <branch> <sha>` lines, one `capsule:` line, next steps). PC: /handoff. Cloud: `python
  plans/handoff.py prompt` prints PROMPT_READY, then a one-shot scheduled task and a `HANDOFF <file> <task id>` post on
  #41. The successor starts with `python plans/handoff.py heads` (HEADS_OK; HEAD_MOVED = read #41 and `git log` first).
