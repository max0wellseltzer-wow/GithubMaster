# Handoff 2026-11-24 22:30, session 012R3Cnd: the usage program, and the great loadout

For the next cloud session. Read this, then `workshop/vaults/wayfinder/first-whole-preset/21-the-usage-program.md`.
Start lean: this session grew past 1M tokens of history and paid for it on every turn. Do not repeat that.

## Where things stand (all pushed)
- GithubMaster PR 15 (`claude/amazing-cori-q32nqt`): 21 new pieces (each bug a checker found, fixed); lean-long in
  multi-repo sessions (`presetGHM apply <folder> --local`, packet.state sees every repo inside); executable hooks
  and a `pre-merge-commit` gate (proven: a merge that breaks a selftest is refused); budget.bill counts helpers,
  stream-json output and a /compact's call; experiments E0, E2, E3, E6/E8, E7 merged with their tickets `21-*.md`.
- brain PR 6: oscillatory_audit with 5 holes filled; `usage-discovery` harness (math-discovery repurposed) in
  `protocols/harnesses/discover/`; the 13 maestros installed and named `maestro-01-dial-panel` ... `maestro-13-v31-builder`;
  163 -> ~16 skill selftests failing on Linux (the rest are dead snapshots and a flaky test).
- Cloud environment "GithubMaster research": 10 lean-long limits as variables; the setup script makes hooks
  executable, hides generated folders, applies lean-long to the clone AND to the folder holding the repos.
  It works for real only once PR 15 is on master (the cloud clones master).
- Still running when this was written, on local branches only (`x-e1`, `x-e45`, `x-syn`, `x-preset` in
  `/tmp/.../scratchpad/x-*`): E1 two-session memory, E4/E5 protocols, the synergy lab, the ultra-cloud preset with
  oscillation cycle 3. If this container is gone, they are lost: rerun them from `21-the-usage-program.md`.

## What the numbers say (the bench, list price, verdicts by the usage-discovery harness)
| Lever | Result |
|---|---|
| lean-long | -24% (ticket 20 finals), -42% on the rent-csv task (E7), compactions 10 -> 1 |
| bench noise (E0) | 3 runs a side "wins" on pure noise 11% of the time; 5 a side 0 of 6: judge at 5 v 5 |
| installed skills (E6) | the right skill -57%; but every installed skill adds ~136 tokens to EVERY request (60 skills: +56%) |
| focus.py (E2) | 30/30 answers at 2,675 tokens vs 81,580 for all notes (-97%); indra-corpus never repays its build against it |
| caveman / sutra / braid replies (E3) | all COST once their load is counted; ultracave +10% (noise), loses the must-say fact more often |
| saved prompts (E7) | all TIE with a plain ask; only lean-long moves cost |
| maestro picks (E8) | no better than the finder; v20 reads the session's own last prompts and picks wrong (`--context 0` fixes) |

## Max's last order, word for word
"We must maximize are usage savings and long project optimization workflow stacks using no less then a dozen old
and new connectors, a hundred new claude implements, at least 20 old claude implements (every variable having to
do with claude or that could possible effect claudes output in anyway) and more then 333 /skills that we invented
together and more then 555 /skills that you find of the internet, do this literally or make the /handoff prompt the
next session to do it literally using vivid fascinating techniques and prompt-descriptions-creative-writing"

## The mission, for the next session: THE GREAT LOADOUT
Picture a library of nine hundred doors in a dark building. Every door you hang in the hallway (installed) costs
rent on every single breath the session takes: about 136 tokens a door, every request (E6). Nine hundred doors in the
hallway is about 120,000 tokens before anyone speaks: the building collapses under its own rent. So the doors are not
hung. They are catalogued. A lamp (one finder line in CLAUDE.md, -47% in E6) walks to the right door when the task
knocks, and the rest stay dark and free. This is how 888 skills are used literally without paying for 888.

1. **The catalogue (333 of ours + 555 found).** Ours: `brain/skill-library/` (2,539 folders; Max says his PC holds
   4,000+: ask him to push `C:/brain/skill-library` on a branch, steps are in this session's chat). Theirs: search
   GitHub and the web for Claude Code skills and plugins (anthropics/skills, awesome-claude-code lists, plugin
   marketplaces); vet each (license, no secrets, no network calls at load, a selftest or a smoke run); file them under
   `brain/skills-extras/` with source and license, never in the hallway. Count both; the counts are the receipt.
2. **The lamp.** A piece (`skills.finder`, card 60 `skills.find`) that puts ONE line in a repo's CLAUDE.md and the
   librarian's `find.py` beside it, searching the whole catalogue (ours + found) by the task's words. Race it against
   `skills.base` and against installing the top 20, on the long task, 5 runs a side (E0's rule).
3. **The dozen connectors.** List what the account has (ListConnectors / SearchMcpRegistry), and for each: what it
   would replace (a file read, a web fetch, a manual copy), its schema cost at start (deferred tools cost ~0 until
   loaded: keep ENABLE_TOOL_SEARCH on), and one real task where it saves turns. graphify's MCP server
   (`query_graph`, `get_neighbors`) is the first: this session never queried the graph once, it only rebuilt it.
   Measure "ask the graph" vs "grep and read" on 10 real lookups.
4. **The 20 old implements, every variable.** Every settings key, environment variable, hook event, permission mode,
   output style, model and effort level that can move Claude's output or bill: list them from the Claude Code docs
   (docs.claude.com is on the allowed hosts), mark which lean-long already sets, and give each untested one a
   bench row. A fractal map: factor group -> lever -> row -> verdict (task 2 of this session, not built yet).
5. **The hundred new implements.** Ticket 19 still has ~60 unbuilt cards, and the to-do items of every `21-*.md`
   ticket are more (E0: warm-up session before arm 1, `--paired` by cost; E2: cross-note questions; E3: ultracave on
   a long interactive session; E6: a task search cannot solve; E8: maestro `--context 0`). Build in waves, each piece
   proven on real data, each wave proven or cut before the next.
6. **The oscillation.** Run every wave as a cycle of `brain/skill-library/oscillatory-stack` with the
   usage-discovery harness's gates: lock pushed before the run, tripwire armed, 5 v 5, the meter stressed under three
   weightings, and the next object taken from the softenings. The open hole: intensities are still self-written;
   have a different session score them.

**Max's ruling on the 888, word for word (after this note was first written):** "yes you don't install the 555 and
333 and more you reverse engineer and if you need to install and then delete then thats what you need to do to get
that to happen". So each skill is taken apart, not hung: install it in a throwaway copy, run it on a real task,
measure it with the bench, write down the one mechanism that did the work (a rule, a check, a format, a script),
then remove it. The mechanisms that measure as SAVES become GithubMaster pieces or lines of the lamp's catalogue;
the skill itself stays in the library, dark and free. Log each one: skill, mechanism, row, verdict, removed (yes).

## How to work, learned the hard way here
- The Workflow tool was denied by permissions 3 times this session; Agent helpers worked. Ask Max to pick Auto mode.
- Every helper's "still waiting" stop wakes the lead and re-reads its whole history: tell helpers to wait in one
  blocking command and report in 10 lines.
- `git merge` ran no gate before the `pre-merge-commit` hook existed; one broken merge reached GitHub. Now it does.
- Bench rows (`usage.txt`, `exams.txt`) conflict on every merge: resolve with `git merge-file --union`.
- A skill-library selftest crash on Linux was text 256-399 chars treated as a path (`pov_core.as_path` fixed it).
- `trim.pointer` used to drop its saved output into whichever repo a command ran in; now into the session folder.

## Waiting on Max (exact steps are in this session's last messages)
Merge brain PR 6 now and GithubMaster PR 15; unstage `.githooks` on his PC; push the 4,000+ library; pick Auto mode;
answer: lean-long caveman A/B/C/D (recommended A), delete the stray `skill-maestro-workspace/state/`, sort the 9 old
draft PRs (4, 5, 7, 8, 9, 11, 12, 13, 14).
