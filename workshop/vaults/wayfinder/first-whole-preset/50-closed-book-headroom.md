type: experiment
status: closed 2026-12-05 (cloud session 012R3Cnd, a workflow worker in worktree g-closed)
blocked-by: none

# 50: closed-book headroom

Goal anchor (Max's, verbatim): "Cut a long multi-session project's billed tokens by more than 50% against bare, with
answers still right, proven 5 v 5."

Why this ticket: ticket 42's 10 hard kinds got 81 of 82 from bare haiku, and haiku ran python in 50 of the 82
transcripts. The sheets measured "can run code", not "found and read the right thing". This ticket looks for a sheet
shape where bare haiku is wrong on 15-40% of questions for a fair reason. Shapes tried cheapest first, killed fast.

## Results

| Shape | State | Number |
|---|---|---|
| (b) closed book: same questions, Bash and PowerShell denied by the sheet's `settings`, answer written to `answer.txt` | **killed** | `sheets-headroom-closed.toml`: bare haiku 25 of 25 right; `sheets-lists-closed.toml`: 25 of 25 right; 0 misses in 50 (0%) |
| (c) answer budgets (turn or tool-call limit) | **killed before building** | benchGHM fixes `--max-turns` (200 for build work, 20 for a question; `exam_ask`); a sheet cannot set it, and the task forbids editing benchGHM.py |
| (a) prose and join questions with code keys | **killed before paying** | see below: no structured field to key on, and the tickets sit in the folder every sheet here hides |
| `--close` in `workshop/bench/sheetsGHM.py` | done | selftest 22 of 22 ok (2 new checks); 3 mutations each fail it |
| Paid spend | | $0.6456 list of the $3 cap, 50 rows, haiku, arm bare |

Same 25 questions a sheet, open (ticket 42 rows) against closed (this ticket):

| Sheet | Open right | Closed right | Open $ | Closed $ | Open turns | Closed turns |
|---|---|---|---|---|---|---|
| headroom (ids 01-25) | 24 | 25 | 0.1402 | 0.3616 | 131 | 271 |
| lists (ids 01-25) | 25 | 25 | 0.1471 | 0.2840 | 131 | 379 |

Tools over the 50 closed rows: Grep 207, Read 204, Glob 138, Write 50, Bash 1. The one Bash call (`echo test`, in
`family_presets-25`) came back "No such tool available: Bash": the deny held. The open sheet's one miss
(`preset_set-24`, a format miss) was right closed.

Each sheet was stopped at 25 rows of 42 and 40, to save the cap: with 0 misses in 25, even 17 misses in the 17
questions left would only just reach 40% on sheet 1, and the run showed no sign of it. No miss to read, so no miss
to class fair or unfair.

Why (a) died before a paid run:
- "Which piece's docstring says X was NOT measured": all 220 `install.py` under `loadout/` have a docstring, 53
  say "not measured" somewhere, but only 6 have a `Not measured:` line a key could cut on. Prose elsewhere has no
  field to key on, and a key that guesses at prose is the unfair key this ticket must not write.
- "Which ticket reversed the verdict of ticket N": the tickets are in `first-whole-preset/`, and the exam leaves the
  sheet's own folder out of every copy (`exam()`, `hidden`). A sheet beside the others can never ask about them.
- What is left of (a) is two hops through code (file, then piece, then preset). Haiku already answers those by
  reading, open or closed: `piece_presets` 4 of 4 and `piece_set` 9 of 9 right closed.

Commands that print each number:
- right, cost, tools, turns per closed sheet, from the repo root:
  `python -B -c "import json,collections; rows=[json.loads(l) for l in open('workshop/bench/usage.txt') if '-closed.toml' in l]; [print(s, len(r), sum(x['verdict']=='RIGHT' for x in r), round(sum(x['cost_list_usd'] for x in r),4), sum(x['turns'] for x in r), dict(sum((collections.Counter(x['tools']) for x in r), collections.Counter()))) for s in sorted({x['sheet'] for x in rows}) for r in [[x for x in rows if x['sheet']==s]]]"`
- the open side: the same reader with `'sheets-headroom.toml dcd496ca6740'` / `'sheets-lists.toml e33e9ba6ab6f'` rows,
  kept to the ids the closed rows have
- the 220 / 53 / 6 docstring counts:
  `python -B -c "import ast,pathlib,re; fs=sorted(pathlib.Path('loadout').rglob('install.py')); d=[ast.get_docstring(ast.parse(p.read_text(encoding='utf-8'))) or '' for p in fs]; print(len(fs), sum(bool(x) for x in d), sum(bool(re.search('(?i)not measured',x)) for x in d), sum(bool(re.search('(?im)^ *not measured[^:\n]{0,30}:',x)) for x in d))"`
- the closes: `python -B workshop/bench/sheetsGHM.py . --close <F>/sheets-headroom.toml --out <F>/sheets-headroom-closed.toml`
  printed `kept 42, dropped 0`, label `ace02f5cf631`; for lists `kept 40, dropped 0`, label `2110f48aa6eb`
- the runs: `python -B workshop/bench/benchGHM.py --exam . --questions <F>/sheets-<name>-closed.toml --model haiku --arm bare`

## What is a result and what is a lead

Result:
- Closed book adds no headroom for bare haiku on these 10 kinds: 50 of 50 right with Bash gone. Haiku did not need
  python; it needed only Grep and Read, and it used them well. Ticket 42's guess (the traps never fired because
  haiku scripted) is wrong: with scripting gone the traps still did not fire.
- The closed keys are sound: each kept question's closed key passed the right answer and failed a wrong one and no
  file (`closed_holds`), 82 of 82.

Lead (not a result):
- Closed book costs about twice as much as open on the same questions (headroom $0.3616 against $0.1402, lists
  $0.2840 against $0.1471; one run a side). So a preset that cuts Bash would show as a cost, not as wrong answers.
- One run a sheet, 25 of each. A second run might show a miss; it would not reach 15%.

## Weakest point

Both sheets were stopped at 25 questions. The 17 and 15 questions not asked include long `hook_set` and
`piece_set` lists, the kinds most likely to break without a script. That they would all be right is read off the
first 25 (lists sheet 25 of 25, 9 of them `hook_set`), not measured.

## Next decider

Lookup sheets on this repo have no headroom for bare haiku, open or closed. Max decides: (a) drop "haiku misses
15-40%" as a goal for lookup sheets, and measure quality on work tasks (ticket 23's wide-resume sits at haiku 6 of
10); or (b) let a sheet set a turn budget, which needs a change to `exam_ask` in benchGHM.py by its owner, then try
shape (c). (a) costs nothing more; (b) costs a benchGHM change and about $0.4 a closed sheet.

## Files

- `workshop/bench/sheetsGHM.py`: `--closed` (closed(), closed_holds(), CLOSED_*), `--close` (close_sheet()), and
  selftest checks for both
- `workshop/vaults/wayfinder/first-whole-preset/sheets-headroom-closed.toml` (label `ace02f5cf631`)
- `workshop/vaults/wayfinder/first-whole-preset/sheets-lists-closed.toml` (label `2110f48aa6eb`)
- `workshop/vaults/wayfinder/first-whole-preset/base.txt`: two pin lines, the open sheets' base `4aa7bbe4`
- `workshop/bench/usage.txt`: the bench's 50 rows

Mutations of the `--close` checks, each in a scratch copy outside the repo, each failing the selftest:
1. a question whose key proves no answer is not dropped: "--close: a question whose key proves no answer..." FAILS
2. the closed twin drops the sheet's `settings` line: "--close: the open hard sheet closed after the fact..." FAILS
3. the closed twin keeps the open ask (no closed-book words): the same check FAILS

## Not verified

- Questions 26-42 of sheet 1 and 26-40 of sheet 2 were never asked closed.
- No second run, no other model, no preset arm.
- The plan probe before the runs (one haiku turn) wrote no usage row; its cost is not in the $0.6456.
- When I stopped the first exam, `pkill -f "claude -p"` was run machine-wide. At that moment `pgrep` showed only
  this worker's exam, but a `claude -p` of another worker on this machine may have been stopped too. Not checked.
- That `--closed` (a new draw) and `--close` give the same sheet for a real repo: checked on the made-up repo only.
