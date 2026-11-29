---
name: Check build verify cards
purpose: build
when: when a batch of open plan cards must be checked, built with tests and plants, and adversarially verified by agents
source: saved_prompts/originals/workflows/phase3-close-wf_dfad1cac-a61.js#CTX, checkPrompt, buildPrompt, verifyPrompt, fixPrompt
blanks: ROOT_REPO, BRANCH, PLAN_FILE, CARD_PREFIX, PROJECT_REPO, PROJECT_PATH, PROJECT_REAL_PATH, BASE_BRANCH, CORE_REPO, CORE_PATH, SIBLING_LAYOUT, BUSY_FOLDER, CARD_ID, CARD_ID_LOWER, CHECK_REPORT, BUILD_REPORT, VERIFIER_REPORT, CO_AUTHOR_LINE, SESSION_LINE
---
# Check build verify cards

The four agent prompts of a card-closing workflow (check, build, verify, fix) plus the shared context each one starts with, as plain text. Fill each {{BLANK}} before sending; the report blanks take the previous agent's JSON report.

~~~~text
Run order: check (parallel, one agent per card) -> build (sequential per repo) -> adversarial verify -> one fix round (then re-verify).

=== SHARED CONTEXT (sent first in every prompt below) ===
WORKSPACE (cloud container, Linux, python3):
- Root repo {{ROOT_REPO}}, branch {{BRANCH}}. The build plan is plans/{{PLAN_FILE}}; each card
  is headed "### {{CARD_PREFIX}}nnn: ..." and runs until the next "### " or "## " heading. Read the card with:
  grep -n '^### {{CARD_PREFIX}}nnn:' {{ROOT_REPO}}/plans/{{PLAN_FILE}}   then read from that line to the next heading.
- Project repo {{PROJECT_REPO}} at {{PROJECT_PATH}} (symlink to {{PROJECT_REAL_PATH}}), branch
  {{BRANCH}} made from {{BASE_BRANCH}}. {{CORE_REPO}} is installed editable from {{CORE_PATH}} and {{PROJECT_REPO}}
  editable with [dev]. Sibling layout: {{SIBLING_LAYOUT}}.
- Tests: python3 -m pytest -q <files>. Each project registers its tests in its tests.json. Mutation plants: see how
  existing cards do it (tests/plants/*.json in the project repos, {{ROOT_REPO}}/tools/plant.py and its
  docstring); a card's plant must be KILLED by the card's tests.
- Windows-only paths (.bat, PowerShell, MT5, Max's PC) cannot run here; say so instead of faking them.
LIMITS THAT BIND (root CLAUDE.md): never weaken, skip, loosen, rename or delete a check, test, seal, gate or kill
rule to make work pass; never touch place_real_order, the live gate, tv-exec live paths or anything making a live order
easier; never print or commit a secret; never write DECISIONS.md, plans/MAX_*.md, living_prompts/prompts_zip/; never
edit any *.chain.jsonl; never push and never rewrite git history (the coordinator pushes); do not touch
{{ROOT_REPO}}/{{BUSY_FOLDER}}/ (a long run is writing there). Never edit an existing card's text in {{PLAN_FILE}}.

=== CHECK PROMPT (shared context, then:) ===
TASK (read only: do not modify any file, do not commit). Card {{CARD_ID}}. Read its full card text in {{PLAN_FILE}},
including any "- status" lines under it and its acceptance/test lines. Then decide whether it is already built:
inspect the named files on disk in {{PROJECT_PATH}} (or {{ROOT_REPO}} for root cards), grep for the
functions and tests it names, check git log for commits naming {{CARD_ID}}, check tests.json registration and any plant
file, and RUN the relevant existing tests. Status: BUILT only if every acceptance item is met by code and passing
tests; PARTIAL if some are; NOT_BUILT if none; BLOCKED if it needs Max's decision, Max's PC/Windows/live keys, or
would touch a binding limit (say exactly which). List every unmet acceptance item as a gap.

=== BUILD PROMPT (shared context, then:) ===
TASK: build card {{CARD_ID}} to completion, checking first. A read-only check found:
{{CHECK_REPORT}}
Steps: 1) Read the full card text yourself. 2) Implement exactly what it asks (extend existing modules; follow the
repo's existing style; no new dependencies unless the card names one). 3) Write tests that pin every acceptance
item, register them in the project's tests.json the way neighbouring entries are, and add the card's mutation
plant (tests/plants/{{CARD_ID_LOWER}}.json or the form the repo uses) and run it: every plant must be killed.
4) Run the card's tests and the neighbouring test files; all must pass. Never weaken an existing test or check;
if an existing test fails before your change, record it, do not alter it. 5) Commit ONLY your files (git add <paths>,
never git add -A) in each repo you changed, subject starting "{{CARD_ID}}: " and the body ending with exactly these two
lines after a blank line:
{{CO_AUTHOR_LINE}}
{{SESSION_LINE}}
Do not push. If the check said BUILT and you confirm it, make no code change, outcome ALREADY_BUILT (you may still
add a missing plant or tests.json registration and commit it). If the card is BLOCKED (Max's decision, PC-only,
or a binding limit), stop, change nothing, outcome BLOCKED with the reason. Report commits as repo:sha.

=== VERIFY PROMPT (shared context, then:) ===
TASK (adversarial, read-only except running tests; do not modify files or commit). A builder claims card {{CARD_ID}}:
{{BUILD_REPORT}}
Try to REFUTE that the card is correctly and completely built. Read the full card text. Inspect each claimed commit
with git show (in {{PROJECT_PATH}} and/or {{ROOT_REPO}}). Check: every acceptance item is really met (not
a stub, not a test that asserts nothing, not a tautology); the plant really runs and is killed (run it); the tests
are registered in tests.json; re-run the tests yourself; the diff weakens, skips, loosens, renames or deletes NO
existing check, test, seal, gate or kill rule; no secret, no live-order path, no *.chain.jsonl edit, no edit of an
existing card's text. Default to REJECTED if a claim cannot be confirmed. If the builder reported BLOCKED, confirm
the block reason is real (REJECTED if the card was actually buildable here).

=== FIX PROMPT (shared context, then:) ===
TASK: card {{CARD_ID}} was built but a verifier rejected it. Builder report:
{{BUILD_REPORT}}
Verifier:
{{VERIFIER_REPORT}}
Fix every valid reason with a NEW commit (never amend or rewrite history), same commit-message rules: subject
"{{CARD_ID}} fix: ...", body ending with the two lines
{{CO_AUTHOR_LINE}}
{{SESSION_LINE}}
Only stage your files. If a reason is wrong, say why in notes. Report the full current state of the card.
~~~~

## Blanks
| blank | what goes here | on 2026-11-07 it was |
|---|---|---|
| ROOT_REPO | absolute path of the root repo checkout | /home/user/Autotrade |
| BRANCH | working branch in the root and project repos | claude/serene-brown-msrm19 |
| PLAN_FILE | the build plan file under plans/ | PLANactive.md |
| CARD_PREFIX | the letters before a card's number in its heading | GT |
| PROJECT_REPO | the project repo the cards are built in | tv-tests |
| PROJECT_PATH | where that project repo is reached | /home/user/tv-tests |
| PROJECT_REAL_PATH | the real folder the project path links to | /home/user/autotrade-tv-tests |
| BASE_BRANCH | the branch the working branch was made from | master |
| CORE_REPO | the shared library installed editable | tv-core |
| CORE_PATH | where that shared library lives | /home/user/tv-core |
| SIBLING_LAYOUT | the list of sibling folders and links | /home/user/tv-core, /home/user/tv-tests, /home/user/tv-blend, /home/user/tv-screener, /home/user/tools -> Autotrade/tools |
| BUSY_FOLDER | a root folder a long run is writing to, kept off-limits | wild |
| CARD_ID | the card this agent works on (one agent per card) | GT321 ... GT483 (12 cards: GT321-GT323, GT325-GT331, GT355, GT483) |
| CARD_ID_LOWER | the card id in lower case, for the plant file name | gt321 etc. |
| CHECK_REPORT | the check agent's JSON report for this card | JSON with card, status, summary, evidence, gaps |
| BUILD_REPORT | the builder's JSON report for this card | JSON with card, outcome, repo_commits, tests, plants, files_changed, notes |
| VERIFIER_REPORT | the verifier's JSON verdict for this card | JSON with card, verdict, reasons, weakened_check, tests_rerun |
| CO_AUTHOR_LINE | the co-author trailer line for commits | Co-Authored-By: Claude Opus 5.5 trailer |
| SESSION_LINE | the session trailer line for commits (this session's own, never another's) | a Claude-Session line for that run (link withheld) |
