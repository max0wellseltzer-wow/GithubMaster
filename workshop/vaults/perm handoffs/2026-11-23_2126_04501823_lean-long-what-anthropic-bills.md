# lean-long: cutting what Anthropic actually bills (2026-11-22 to 2026-11-23)

Session 04501823, worktree `C:\GithubMaster\.claude\worktrees\token-savings-optimization-a72485`, branch
`claude/jolly-bouman-80ef8c`, head `081a987`, 14 commits over `184eaa9`. Nothing pushed, nothing merged.

## The picture in one paragraph

A long Claude Code task is billed mostly for its cache, not its words. Writes to the prompt cache were 51-62% of
cost; output about 15%; thinking almost nothing. Each turn re-reads everything already in the context, and a
published study of 2,848 billed Claude Code runs found the harness's own prefix (system prompt plus tool
definitions) was 74.7% of cost. So the savings live in three places: what a session carries before anyone types,
what enters the context and stays there, and how many turns re-read it. Squeezing tool output alone can raise the
bill, because the agent takes extra turns to get back what was cut.

## What is proven (five runs an arm unless said; every run right; list $ from the billed total)

| result | numbers | where |
|---|---|---|
| lean-long about halves the long task | median $0.213 vs bare $0.399; after the fractal fix every lean-long run ($0.16-0.26) was under every bare run ($0.36-0.47) | ticket 09 |
| lean-long 36% under bare on resume after /clear | $0.366 vs $0.568 (both sessions) | ticket 09 |
| the code-written packet steadies the session that re-orients | session 2 $0.14-0.16 with it, $0.16-0.35 without (touching at $0.16: not yet a receipt) | ticket 09 |
| tools.lean carries most of lean-long's saving | without it the median rises to $0.365 (ranges overlap) | ticket 09 |
| 5-minute prompt cache wins when no person is in the run | lean-long median $0.160 vs $0.213; bare $0.336 vs $0.399 (3 runs) | ticket 09 |
| 1-hour cache wins for Max's interactive sessions | 5m would cost 1.261x on 400 real transcripts (9.1% of calls follow a pause over 5 min) | `--ttl 400` |
| denying ToolSearch backfires | start 32,998 -> 58,533 tokens | ticket 09 |

Not proven: reads.once, reads.outline, reads.fence, memory.recipes, trim.pointer's pytest cut. The bench's tasks read
only a few files each, so these had nothing to do. In Max's real sessions they target real bytes: unchanged re-reads
7.0% of Read bytes, whole reads over 400 lines 17.7%.

## What was built (all selftested, all through the gate)

- Pieces: `loadout/kits/tools/tools.lean`, `reads/reads.once`, `reads/reads.outline`, `reads/reads.fence`,
  `packet/packet.state`, `memory/memory.recipes`; `trim/trim.pointer` now cuts a failing pytest to its evidence;
  `fractal/fractal.base` keeps its cards in `graphify-out/` (a `fractal-out/` folder broke Autotrade.3's filing check
  and every session there paid turns for it).
- Presets: `loadout/presets/lean-long.json` (proven), `lean-deep.json` (lean-long plus the read and memory savers;
  kept only if it beats lean-long).
- Bench (`workshop/bench/benchGHM.py`): `--arm <preset>~<piece>` (leave-one-out), `--rent` (ranges, a RECEIPT only
  when the ranges part, whole preset against bare, rows grouped by `pieces_sha`), `--startload <repo>`,
  `--unused <repo>`, `--ttl N`; build tasks with a resume phase; `modelUsage` read for whole-run tokens; one-shot
  calls (judge_check, replays) on a 5-minute cache.
- Tasks with hidden tests: `long-task/long-exam.toml`, `long-exam-5m.toml`, `resume-exam.toml`, `read-task/read-exam.toml`.
- The catalog of fifty savers with sources: `workshop/vaults/wayfinder/first-whole-preset/10-fifty-savers.md`.
- Skill for any session: `C:/brain/skill-library/usage-savers/SKILL.md` (the librarian finds it; not committed:
  `C:/brain` had others' uncommitted changes).

## Read these, in this order

1. `workshop/vaults/wayfinder/first-whole-preset/MAP.md` (Max's rulings, quoted)
2. `.../09-what-the-prefix-costs.md` (every measurement, newest at the end)
3. `.../10-fifty-savers.md` (what to build next and why)
4. `.../08-implements-as-arms.md`, `06-measuring-harness.md`

## Waiting on Max

- `tools.lean` (this branch) or `deny.tools` (the `gifted-lamarr-1781ec` worktree, uncommitted there, already in its
  solo-recall). The duplicate guard will refuse both when the branches meet. The numbers favour tools.lean.
- Whether to merge this branch.
- `--unused` found graphify's and context7's MCP servers never called in 1,680 transcripts (graphify is used by its
  command line), the six claude.ai connectors never called, and 61 of 98 listed skills never called. Candidates for
  Max to cut, not cuts.
- Older: four inert hook files in `C:\GithubMaster\.git\hooks\` (Graphify's installer, via an exam copy).

## Next, in order

1. A task that reads like Max's sessions (many files, re-reads, big whole reads), so the read savers can be judged;
   then lean-deep and its leave-one-out arms on it, five runs each.
2. From the catalog: diff on a changed re-read (15), byte-stable SessionStart text (8), unused connectors denied
   per repo (4), code mode for repetitive jobs (29).
3. Ticket 07, the preset draft, once the arms above have receipts.

## Traps already paid for

- One run says nothing: the same arm cost 2.0x and 2.6x apart on the same task. Five runs, ranges, then a verdict.
- The result event's `usage` can hold only what followed the last compaction; use `modelUsage`.
- Bench sessions read through Bash (grep, sed -n) far more than Max's sessions do; a saver on Read looks idle there.
- A heredoc with a backslash is refused by a hook: write the script with Write, then run it. A failed Python
  `open(..., "w")` truncates the file first.
- Hooks copied into a repo must stand alone; the duplicate guard refuses a second helper of the same name, and the
  island check wants new code joined to what calls it (memory.recipes' installer runs its selftest for that reason).
- Commits run the gate (about 2 to 3 minutes): run them in the background or with a long timeout.

## Max's standing rules (word for word where quoted)

"Never report a value you can't prove; emit a status instead." "Don't trust the AI about itself." "longer and
cheaper is for sure the first build I want to make with you." A stackable is "allowed unless it changes what the
preset fixes." "The preset always always always wins." Keep GithubMaster concise and clean.
