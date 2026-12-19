# lace-8: which tools pay for their place in the start load?

Run 2026-12-06, haiku. Files: `tools.py` (runner, table), `rows.jsonl` (240 runs), `start.jsonl` (30 start probes in
an empty folder), `start-home.jsonl` (start probes at `/home/user`), `rows-8b.jsonl` (lace-8b, below).

## Question
Max, 2026-12-06: "consider expanding the tool list. Starting context can be absolutely worth the usage savings it
provides (some tools pay for themselves)". The lace-3 to lace-7 harnesses gave a lean session six tools: Read, Edit,
Write, Bash, Grep and Glob. Does adding a tool back ever make a session cheaper or more often right?

## Method
- Arms. Each is the lean six plus one tool, with no MCP, slash commands or settings, except the last two.
  - `lean`: the six only (the base).
  - `+ToolSearch`, `+Task`, `+Skill`, `+Monitor`, `+WebSearch`, `+Workflow`.
  - `+NotebookEdit`: a control. Nothing here needs it, so its row is the price of one unused schema.
  - `+settings`: the six plus ToolSearch, with settings, CLAUDE.md files and MCP servers loaded (MCP deferred). The
    MCP servers are registered for `/home/user` only, so they load in the open runs, not in the empty-folder start
    probe or the fix runs (a temporary copy).
  - `default`: a normal session, but with the harness deny list: no WebFetch, WebSearch, Task or Agent on fixes, and
    also no Edit, Write or NotebookEdit on open questions. Its start probe ran without that deny list.
  An arm's added tool is taken off the deny list the harnesses otherwise apply (Task, WebSearch).
- Tasks, 2 reps each, arm order rotated per task:
  - `fix`: 6 bug fixes. These are the 4 lace-4 fixtures plus the 60 KB lure versions of fx-deep and fx-registry from
    lace-6, run with lace-3's `drive.py`. Right means the tests pass and the tests are untouched.
  - `open`: 6 lace-7 questions, graded by code: cache-weight, brain-core, clinic-list, what-prices-tokens, coroner-what
    and next-refresh. These are the questions where lace-7's arms differed, or that need a search.
- Whether the model called the added tool is counted from each open run's transcript. Fix runs keep no session id, so
  for them it is not known.

## Result

| arm | start tokens (empty folder) | fix right | fix mean $ | open right | open mean $ | all right | all mean $ | runs that called the added tool |
|---|---|---|---|---|---|---|---|---|
| lean | 7,790 | 12/12 | 0.0027 | 11/12 | 0.0053 | 23/24 | 0.0040 | - |
| +ToolSearch | 7,698 | 12/12 | 0.0026 | 8/12 | 0.0056 | 20/24 | 0.0041 | 0 |
| +Task | 10,493 | 12/12 | 0.0029 | 10/12 | 0.0047 | 22/24 | 0.0038 | 0 |
| +Skill | 7,792 | 12/12 | 0.0025 | 11/12 | 0.0047 | 23/24 | 0.0036 | 0 |
| +Monitor | 10,710 | 12/12 | 0.0031 | 11/12 | 0.0046 | 23/24 | 0.0038 | 0 |
| +WebSearch | 8,365 | 12/12 | 0.0029 | 9/12 | 0.0051 | 21/24 | 0.0040 | 0 |
| +Workflow | 16,139 | 12/12 | 0.0030 | 10/12 | 0.0055 | 22/24 | 0.0042 | 0 |
| +NotebookEdit | 8,423 | 12/12 | 0.0027 | 10/12 | 0.0053 | 22/24 | 0.0040 | 0 |
| +settings | 7,699 | 12/12 | 0.0025 | 12/12 | 0.0049 | 24/24 | 0.0037 | 2 of 12 open (ToolSearch) |
| default | 26,127 | 12/12 | 0.0049 | 10/12 | 0.0062 | 22/24 | 0.0056 | - |

Start probes are 3 per arm and agree to within 2 tokens. At `/home/user`, where the open questions ran, the first call
of an open run carried a median of 7,223 tokens for lean, 9,213 for `+settings` and 23,476 for default.

The last column was recounted from the transcripts. The `used` field stored in `rows.jsonl` is 0 for every row: the
main run was recorded before `tools.py` counted ToolSearch for the `+settings` arm, so it missed that arm's 2 calls
(both on next-refresh, loading a graph tool). The other arms' 0s hold on recount.

`tools.py --table` also prints a "pays?" column. Read the next section before trusting it.

## What this says
1. **On these 12 tasks the lean-plus-one arms never called their added tool: 0 of 84 open runs.**
   - In two of those arms the tool was probably not loaded at all. `+ToolSearch` started 92 tokens smaller than lean
     and `+Skill` 2 larger, too little for a tool schema: with no MCP server nothing is deferred, and with slash
     commands off no skill is listed. The other five arms (60 open runs) had their tool and never used it.
   - `+settings` called ToolSearch in 2 of 12 open runs. Default called ToolSearch 3 times and Skill once in its 12.
   - So here a tool could not pay for itself; it could only cost its schema. So here a tool could not pay for itself; it could
   only cost its schema. This does not refute "some tools pay for themselves". These tasks do not need subagents, the
   web, skills or background jobs, so a fair test needs tasks that do.
2. **Because the added tools were never used, the lean-plus-one arms behave like lean.** Their spread is the noise
   floor of this design: all-right 20 to 23 of 24 and mean $0.0036 to $0.0042, with lean in the middle. The "pays?"
   verdicts (yes for Skill, Monitor and `+settings`, no for the others) are inside that band, so they are noise. The differences on
   open questions come mostly from cache-weight and clinic-list, where every arm scores 0/2 to 2/2.
   - cache-weight still uses lace-7's narrow key (it marks `bill.py` answers wrong; see lace-7).
3. **What an unused tool costs is its schema, and the cache keeps that cheap.**
   - Start tokens over lean: Workflow +8,349, Monitor +2,920, Task +2,703, NotebookEdit +633, WebSearch +575.
   - Skill +2: with slash commands off, no skills are listed, so this arm had nothing to call (fixed in lace-8b).
   - ToolSearch -92: with no MCP servers there is nothing to defer.
   - Even Workflow's +8,349 tokens moved the mean by about $0.0002 a run, because after the first call the schema is
     read from cache at a tenth of the input price.
4. **Settings with deferred MCP (`+settings`) cost no more than lean on open questions**, where its MCP servers
   loaded ($0.0049 against $0.0053, 12/12 against 11/12). On fixes it loaded no MCP server, so its fix column says
   nothing about MCP.
   **The default arm cost 39% more than lean** ($0.0056 against $0.0040) for 22/24 against 23/24.
   - The fix tasks show it most clearly: $0.0049 against $0.0025 to $0.0031 for every lean-plus-one arm.
   - At `/home/user` its first call carried a median of 23,476 tokens, 3.3 times lean's 7,223.

## Limits
- One model (haiku). 2 reps of 12 tasks per arm. At this n, a 1-in-24 difference in right answers means nothing.
- The start probes ran in an empty folder, which shows the price of the tool list alone. The `/home/user` first-call
  figures include that folder's settings.
- Tool use was counted for open runs only.
- The harness and its rows sat inside `/home/user`, the folder the open questions searched (lace-7 found 5 runs whose
  tool results held row JSON). Moving keys and rows out of that folder is still to do.
- A rerun of the same `+settings` arm in lace-8b scored 8/12 on open questions against 12/12 here, at the same cost.
  That difference is the drift between two batches on the same flags.

## lace-8b: ToolSearch with MCP loaded, and Skill with skills listed
72 runs, haiku, 0 failed: the same 12 tasks, 2 reps, three arms.
- `+settings`: the six plus ToolSearch, with settings, CLAUDE.md files and MCP servers loaded.
- `settings-noTS`: the same without ToolSearch, so every MCP tool loads in full.
- `+Skill-listed`: `+settings` plus Skill, with the skill listing on.

| arm | start at /home/user | fix right | fix mean $ | open right | open mean $ | all mean $ | runs that called the added tool |
|---|---|---|---|---|---|---|---|
| +settings | 9,771 | 12/12 | 0.0028 | 8/12 | 0.0048 | 0.0038 | 4 of 12 open (ToolSearch) |
| settings-noTS | 25,042 | 12/12 | 0.0025 | 10/12 | 0.0086 | 0.0056 | - |
| +Skill-listed | 17,965 | 12/12 | 0.0049 | 11/12 | 0.0070 | 0.0060 | 0 of 12 (Skill) |

The start figures are one probe each (`start-home.jsonl`).

1. **ToolSearch pays for itself as soon as MCP servers load.**
   - On open questions, which ran at `/home/user` where the MCP servers load, the arm with ToolSearch cost $0.0048
     against $0.0086 without it, 44% less. It was cheaper on every one of the 6 questions: by 7% on coroner-what and 37% to 61%
     on the other five, with 2 runs per question.
   - The cache state was not controlled. Each arm's runs share a warm cache with its own earlier runs.
   - It also started 15,271 tokens smaller.
   - It called ToolSearch in 4 of 12 open runs, once to reach a graph tool.
   - Its right count is lower (8/12 against 10/12), from clinic-list 0/2 and what-prices-tokens 1/2. Every lean-plus-one
     arm in the main run scored between 8/12 and 11/12 on the same questions, so that is inside the noise band
     measured above.
   - The fix tasks run in a temporary copy, where no project MCP server loads, so there the two arms cost the same
     ($0.0028 against $0.0025).
2. **The skill listing does not pay on these tasks.** With skills listed, Skill was called 0 times in 12 open runs.
   The arm cost 79% more than `+settings` on fixes ($0.0049) and 45% more on open questions ($0.0070), from unrounded
   means. The listing is
   about 8,200 start tokens, the same order lace-1 measured (about 8k tokens a session).
3. `tools.py --table` marks both of the other arms "pays? yes" against `+settings`. The rule counts any higher right
   count as a win, so 22/24 and 23/24 against 20/24 pass it although they cost 46% and 57% more. At this n, read the
   cost columns and ignore that column.

## What this means for the tool list
- Keep the six for a session that loads nothing else. `fix-tests` (`loadout/kits/limit/run/run.fixtests`) does this.
- When a session keeps settings and MCP servers, add ToolSearch. It is the one tool here that paid for itself in this
  sample: 44% cheaper on open questions at `/home/user`. It is not measured on fixes with MCP loaded.
- Leave the skill listing off for bug fixes and lookups. Whether a listed skill pays on a task that needs one is the
  next thing to test, together with Task and WebSearch on tasks that need subagents or the web.
