# What the neural lace should be: the day's six studies in one page (2026-12-04)

The neural lace is the setup around a Claude Code session that should make each session cheaper and more focused.
Six studies tested pieces of it today (`../2026-12-04_lace-0` to `lace-5`).

An adversarial check then recomputed 186 of their claims from the data, with three skeptics per claim. 41 failed and
were corrected on the pages; the list is `audit-refuted.txt`. Three more skeptics then checked this page. The numbers
below are the corrected ones.

**Scope of everything here:** bounded bug fixes, where a failing test names the problem, on small Python fixtures
(4 to 14 KB), mostly with haiku. No arm was tested on open exploration. lace-0 and lace-5 show that open exploration
is most of real cost.
*(2026-12-06: lace-6 since covered 20 to 480 KB, and lace-7 tested lean sessions on a small set of open questions;
see the update below.)*

## For a bounded fix, by project size

1. **A few files: send the whole project in one call with no tools.** The driver runs pytest, sends every non-test
   file and the failure text, and retries once. *(2026-12-06: overturned on cost by lace-6; the runs below were helped by the prompt cache. See the update.)*
   - haiku was right 11 of 12, at $0.0008 to $0.0029 (lace-4 `rows-wide.jsonl`).
   - That is 0.20 to 0.52 of a default session's cost.
   - It was cheaper than a lean session on three of four fixtures. On fx-twostage it cost $0.0029 against $0.0027.
2. **Anything bigger: start a lean session.** That is a session with six tools:
   `--tools "Read,Edit,Write,Bash,Grep,Glob" --strict-mcp-config --disable-slash-commands --setting-sources ""`,
   plus `--disallowedTools "WebFetch,WebSearch,Agent,Task"` as in `drive.py`.
   - It was right 18 of 18 (lace-3 and lace-4), at about 0.42 to 0.58 of a default session's cost.
   - Nothing about the task has to be guessed.
   - Most of the saving is the built-in tool list: a first call holds 26,120 tokens without the cut, 7,785 with it
     (lace-3).
   - This lever is not new. `workshop/vaults/wayfinder/first-whole-preset/15-what-the-prefix-costs.md` found that
     `tools.lean` cut a bare start from 32,998 to 16,027 tokens and carried most of lean-long's saving. What is new is
     the size of the effect on short fixes.
3. **Driver that sends only what the tests import: not by default.**
   - When it saw the cause it was right 6 of 6, at 3.8 to 7.9 times cheaper than a default session. Against a lean
     session that is only 1.6 to 3.6 times cheaper (lace-3).
   - When the cause was out of view it was right 0 of 9 (lace-4).
   - Nothing tells in advance which case a task is in. Without such a predictor, the lean session is the safer choice.
   - Break-even, from mean costs over the four lace-4 fixtures: the driver must succeed in more than about 36% of
     fixes to beat a default session, and about 78% to beat a lean session.
4. **A bigger model does not fix a blind driver.** sonnet sent only the imports was right 0 of 5 when the cause was
   out of view. Sent everything, it was right 8 of 8, at 8 to 22 times haiku's price (lace-4 `rows-sonnet.jsonl`).
   Choose what to send before choosing the model.

## What did not hold (do not build)

- **Map cards before the first call:** no saving on lookups or open questions over 90 sessions (lace-2).
- **Prefetching what a script could know:** at most about a tenth of real finding could have been handed over first,
  about 4 to 5% of all cost. Most finding is open search, chained reads and one-off analysis (lace-5, one
  research-heavy session family).
- **Cutting our own start pieces:** none of the hooks, rules or cards measured in lace-1 were both safe and worth
  cutting. The large piece is the built-in tool list. `--tools` cuts it for one run. Whether a repo setting cuts it
  for every session was not tested here.
- **The read-only Bash allowlist (lace-2 v2):** refusals did not drop (46 of 150 against 47 of 160). Compound commands
  and variables that can't be checked before they run still trigger the refusal.

## Update 2026-12-06: lace-6, lace-7 and lace-8

Each was checked afterwards by reviewers told to refute it; their corrections are on the study pages.

- **lace-6 (`../2026-12-06_lace-6-size-threshold`): there is no project size from 20 KB to 480 KB where sending the
  whole project beats a lean session.**
  - Lean was right 190 of 192 times, its mean cost per size between $0.0026 and $0.0033, almost flat with size.
  - Whole-project sending (wide) was right 114 of 144. On a first run, before its own repeats could read the prompt
    cache, it cost 1.4 times lean at 20 KB and about 84 times at 480 KB.
  - Above about 100,000 prompt tokens, Haiku 5.5's price is 5 times higher
    (`loadout/kits/limit/budget/budget.bill/prices.json`).
  - Stale copies of the buggy file hurt wide on 2 of 4 fixtures: fx-datafile 13/18 to 1/18, fx-twostage 16/18 to
    12/18.
  - Wide's one win is a few seconds of wall time. On cost, item 1 above did not hold at any size tested
    (20 KB and up). Below 20 KB was not measured on first runs.
- **lace-7 (`../2026-12-06_lace-7-lean-open`): on open questions, lean showed no sign of losing accuracy.**
  - With two answer keys widened, lean was right 32 of 36 and default 31 of 36, at 61% of default's mean cost.
  - The sample is small (12 questions, haiku), and at the multi-repo root no CLAUDE.md loaded at start (some arrived
    mid-session in default runs, none in lean), so what the repo maps are worth was not tested.
  - Cutting only the tool list, with MCP servers still loading, cost 25% more than default. Its later calls rewrote
    more of the cache.
- **lace-8 (`../2026-12-06_lace-8-tool-value`): added tools were never called in the open runs** (calls on fix runs were
  not recorded).
  - Task, Skill, Monitor, WebSearch, Workflow and NotebookEdit were each added to the lean six. None was called in their 84
    open runs (in two of those arms the tool was probably not even loaded), so they only added start tokens (Workflow
    +8,349). The arms' spread is noise.
  - The one tool with a measured job is ToolSearch, when MCP servers load. It keeps their tools deferred: 9,771 start
    tokens with it, 25,042 without, and 44% cheaper on open questions (lace-8b on that page, 2 runs per question).
  - Whether Task, WebSearch or a listed skill pays for itself needs tasks that call for them. That is not tested yet.
- **Built from these:** `loadout/kits/limit/run/run.fixtests`. It runs the test command, has one lean session fix
  the code (not the tests), checks that every test file's hash is unchanged and that the tests pass, and prints
  FIXED, NOT FIXED, TESTS TOUCHED, NO RUN or PASS with the cost.
  - Its own measurement (`../2026-12-06_lace-9-fixtests`): 24 of 24 right on the 4 lace-4 fixtures and their 480 KB
    versions with stale copies, exactly the reference files changed, mean $0.0028 a run. Real-repo bugs are not yet
    measured.

## Not measured

- Measured since: the project-size threshold (lace-6) and lean sessions on open questions (lace-7); see the update.
- [IMAGINED] Whether Task, WebSearch or a listed skill pays for itself on tasks that need them.
- [IMAGINED] What a repo's CLAUDE.md map is worth to a session started inside that repo.
- [IMAGINED] Max's own day-to-day sessions. None in this container is known to be Max's.
