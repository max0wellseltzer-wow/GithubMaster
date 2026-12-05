type: result (ticket 40: the survivors of eight pieces' selftests, judged one by one)
status: done for the sample of 40; the every-site pass is a lead (below)
files: the eight pieces' own files only (listed under "What changed")

# 40-survivors-killed: every non-equivalent survivor in a sample of 40, killed

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

Why here: a selftest that cannot fail proves nothing, and the bench's receipts rest on these pieces (budget.bill
prices every arm). `workshop/bench/mutantsGHM.py` plants one small bug at a time and counts what the selftest
catches (ticket 29). Every survivor below was judged: (a) equivalent, (b) dead code, or (c) a real hole, given a case.

## Results (sample 40, default seed 1; the tool's own `caught` line)
Command, before and after: `python -B workshop/bench/mutantsGHM.py <piece> --sample 40`

| piece | before caught/40 | after caught/40 | survivors left (all judged equivalent or not a piece bug) |
|---|---:|---:|---|
| budget.dead | 30 (75%) | 39 (98%) | 1 (a) |
| route.card | 35 (88%) | 40 (100%) | 0 |
| index.sessions | 34 (85%) | 40 (100%) | 0 |
| memory.cloud | 29 (72%) | 37 (92%) | 3 (a) |
| antigram.base | 17 (42%) | 36 (90%) | 4: 3 (a), 1 not testable without pinning (below) |
| budget.bill | 27 (68%) | 40 (100%) | 0 |
| budget.meter | 28 (70%) | 38 (95%) | 2: 1 (a), 1 a mutant of test code |
| memory.changelog | 35 (88%) | 38 (95%) | 2 (a) |
| **all eight** | **235 / 320** | **308 / 320** | 12 |

The draw is the same set of mutants before and after where the site count did not move (budget.dead 94,
route.card 106, index.sessions 247, memory.changelog 313). It moved where code or a test helper outside `selftest()`
changed (memory.cloud 91 -> 101, budget.bill 401 -> 400, budget.meter 557 -> 659, antigram.base 294 -> 295), so those
"after" numbers are a different draw of 40; every "before" survivor of those four was judged anyway (below), and so
was every survivor of the new draws. The after column is from the runs made after the second reader's fixes.

Every-site pass after the work (`--sample 0`, a LEAD, see below; antigram.base, index.sessions and budget.meter rerun
after the second reader's fixes): budget.dead 91/94, route.card 101/106, index.sessions 202/247, memory.cloud 92/101,
antigram.base 229/295, budget.bill 327/400, budget.meter 471/659, memory.changelog 255/313. Total 1768 of 2215.

## Real bugs found and fixed
- **memory.cloud named a mangled file on a rename.** `git status --porcelain -z` writes a rename as `R  new\0old`;
  the old path came back as `row[3:]`, so a staged `git mv memory/old.md memory/new.md` was reported as two files,
  `memory/new.md` and `ory/old.md`. Found while judging survivor `memory_cloud.py:54 > 3 -> > 4`. Fixed in `unsaved`
  (the old path after an R or C row is skipped). New case: a staged rename is named once, by its new name. The old
  parse fails it: `['memory/b2.md', 'ory/b.md']`.
- **budget.bill carried a dead field.** `"when"` in every request was written and read by nothing (grep over
  `loadout/` and `workshop/`); its survivor (`or -> and`) could not be killed. Removed (b), docstring too.

## Every "before" survivor, judged
budget.dead
- (c) `dead_weight.py:67` tool input not kept as a later use; `:68` a non-text block's `text` counted; `:70` a
  tool_result outside a user line; `:53` a message that is not a dict: cases added (an Edit names c.py, a thinking
  block names d.py, a `system` line with a tool_result, a string message, a string block).
- (c) `install.py:15,20,21,23` install was never run by any selftest (install.py had no `def selftest(`): a selftest
  added (a fresh repo, a missing repo refused and not created).
- (a) `dead_weight.py:60 key is not None -> True`: adding None to `seen` changes nothing; a None key never reads it.

route.card (all (c))
- `card_patch.py:86` a console that cannot print (`PYTHONIOENCODING=ascii`) crashed `show`; `:89` `show` with
  nothing kept threw a traceback that still exited 1 (stderr is now checked); `:36` the not-a-git-repo reason;
  `:51` a text of exactly 200 characters; `:90` the last line's line end.

index.sessions (all (c))
- `sessions.py:95` `--db` into a folder that does not exist; `:36` sessions.py run where it lives (only the installed
  copy was tested); `:140,141,147` the floor's edges: a 160-character line, a 25-character four-word line, a line of
  only three-letter words, a line exactly `--gap` turns back (docstring now says "four or more words"); `:160` the
  default of 10 lines.

memory.cloud
- (c) `install.py:23,31-34` the install test lived in `__main__`, so no mutant run saw it: moved into `selftest()`.
- (c) `memory_cloud.py:38` git missing (PATH emptied) crashed `reply`; `:39` a git that failed but printed
  (`rev-parse HEAD no-such-ref`) was read as an answer; `:90` an empty systemMessage was returned when all was safe.
- (a) `install.py:30 resolve -> pass`: equivalent for a Path argument (the only caller passes one).
- (a) `memory_cloud.py:54 > 3 -> > 4`: a row under a folder is never 4 characters. `:78 [:80] -> [:81]`: the cap on
  the state file name; session ids are 36-character UUIDs.

antigram.base
- (c) `antigram.py:175-239` (11 survivors) the bench had no test at all: a made-up two-file corpus where K=2 makes
  one false match and K=3 to 6 none, plus a corpus under the floor (exit 1). `:302,305` the hook as its own
  process (a match prints the lesson; bad stdin exits 0, mute). `:78` a commented-out incident line with five fields.
- (c) `install.py:16,28,38` install.py had no selftest: one added (two installs, one PreToolUse entry, the
  no-transcripts warning given only when there are none, the defaults).
- (a) `antigram.py:163 indent=1 -> 2`: whitespace in a JSON file only json.loads reads.
- (a) `install.py:27,28 resolve/hooks`: equivalent for a Path argument.
- Left, not equivalent, not testable without pinning: `antigram.py:220 [:400] -> [:401]` (how many commands the
  bench times; only the printed count moves; not in the after draw) and `:228 matches() -> pass` in the timing loop
  (only microseconds move; in the after draw). A test of either pins a constant or a clock.
- The after draw (295 sites, after the second reader's fixes) added five more. (c), killed: `:164` a signatures file
  with no `fired` field counted its first fire as 2 (case: an old file fires once, counts 1); `:195` the bench's
  same-act match count was never checked (case: `git push zzz qqq` holds the incident, "1 of 2"); `:123` two
  incidents with one command overwrote each other's lesson (case: `rm -rf build` / `RM  -rf build`, lessons A, B, A
  give one signature "A / B"). (a), left: `:401 return 0 -> None` (main's value goes to `sys.exit`, and
  `sys.exit(None)` exits 0); `:152 not command.strip() -> False` (an empty command has no trigrams, and `matches`
  needs every trigram of a non-empty signature, so the answer is None either way).

budget.bill (all (c) unless marked)
- `bill.py:252` the compaction line's "a /compact's own call"; `:208,198,202,193` merge_bills dropped the unseen
  call, the helpers and their count (the command line always merges): checked on the command line's output;
  `:174` a running total equal to the requests was called stale; `:181` an empty unseen request; `:112` a request
  with 0 output became 1; `:333,261` `--usd-out` alone switched to flat prices; `:279` `--turns` lines without
  `--turns`.
- (b) `bill.py:106` the `when` field: removed (above).
- (a) `install.py:49 sys.path.insert(0 -> 1)`: settings_merge is found either way.
- The new draw added four more, all (c), all killed: the larger output of a request written twice, the /compact's
  call priced, the unpriced token count, flat dollars at full precision (1e9 tokens).

budget.meter
- (c) `budget_meter.py:103` a prompt sent as a list of blocks is a turn; `:113` a tie of 5m and 1h writes is 1h
  (docstring now says so); `:179` `--check` prices the same tie at 1h (case added after the second reader: by hand
  6401/4921, a break); `:151,152,171,180,181` `--check` had one coarse case: by-hand
  ratios 4901/4921 (5-minute) and 6400/4920 (no input_tokens, no cache_creation), and a pair across a /compact;
  `:49` a threshold of 1; `:85` no transcript_path; `:203` no prices.json.
- (a) `install.py:45 resolve -> pass`: equivalent for a Path argument.
- Not a piece bug: `install.py:134` and, in the new draw (659 sites), `install.py:227` are in `cases()`, the
  selftest's helper, which the tool plants because it is not named `selftest`.

memory.changelog
- (c) `changelog.py:112` a header column with no name; `:281` main() with stdout a StringIO crashed;
  `:233` the file deleted while `set` waited for the lock (a lock subclass deletes it at the moment the lock is
  taken: deterministic, no sleep).
- (a) `changelog.py:189 self.held -> True`: `__exit__` runs only after `__enter__` returned, when held is True.
- (a) `changelog.py:224 [:10] -> [:11]`: the 11th character is "T" on both sides or absent; no day compares differently.

## What changed
Only the eight pieces' files: `budget.dead/{dead_weight,install}.py`, `route.card/install.py`,
`index.sessions/{sessions,install}.py`, `memory.cloud/{memory_cloud,install}.py`, `antigram.base/{antigram,install}.py`,
`budget.bill/{bill,install}.py`, `budget.meter/{budget_meter,install}.py`, `memory.changelog/install.py`. No code was
weakened; the two code fixes are above; the three docstring lines say a rule the code already had.

## What is a result, what is a lead
- Result: on the default draw of 40, the eight selftests went from 235 to 308 caught of 320, and every survivor left
  is named above with its reason. One run per piece and side: the tool is deterministic for a seed, so a rerun gives
  the same draw, but the selftests that read the machine's transcripts (index.sessions, antigram.base) depend on them.
- Result: one real bug fixed (memory.cloud's rename), one dead field removed.
- Lead: the every-site pass leaves 447 survivors (budget.meter 188, budget.bill 73, antigram.base 66, memory.changelog
  58, index.sessions 45, memory.cloud 9, route.card 5, budget.dead 3). Only the 17 of budget.dead, route.card and
  memory.cloud were judged (all equivalent); the other 430 are not.

## The weakest point
index.sessions' selftest still grades the largest real transcript under `~/.claude/projects`, and the gate runs it
with the real home. A transcript deleted between the listing and the read would fail it the way antigram.base's
did (not seen; not fixed here, as no reader raised it and the race was not reproduced for it). antigram.base no
longer reads the real folder at all (see "Second reader").

## The next decider
Judge the 430 unjudged every-site survivors, budget.meter first (188, 72% caught): `python -B
workshop/bench/mutantsGHM.py budget.meter --sample 0`. If most are real holes, the sample of 40 undercounts them and
ticket 29's pooled 64% is optimistic for the pieces the bench's dollars rest on.

## Not verified
- Before-counts for every site (only the sample of 40 was run on the old code).
- That the antigram BASELINE FAILS was the transcripts race (eight plain runs here all passed; the crash was
  reproduced only by planting an unreadable `.jsonl`, see "Second reader").
- The new cases on Windows (the PATH-emptied git-missing case and `PYTHONIOENCODING=ascii` were run on Linux only).
- That no open pull request reads budget.bill's removed `when` field (checked against this branch only).
- Selftest wall time added by the new cases (antigram.base's selftest went from 0.04 s to 0.64-0.78 s in the tool's
  `selftest` column, after the second reader's fixes).

## Second reader
A skeptic reviewed the first commit and reported four findings. Each was reproduced first.
- **Blocker: antigram.base's install selftest crashed when a transcript vanished mid-scan, and the gate runs it.**
  Eight plain runs here all exited 0 (no other session was deleting transcripts), so the race itself was not seen.
  The cause was: `transcript_commands` on a folder holding an unreadable `x.jsonl` (a dangling link) raised
  FileNotFoundError. Fixed both ways the reader asked: `transcript_commands` now skips a file that raises OSError
  (the same planted folder now gives `[]`; a real install is protected too), with a case (a `gone.jsonl` that is a
  folder is listed and skipped); and the default-transcripts case now runs install.py in a subprocess with HOME and
  USERPROFILE at a temp home holding one known transcript of two commands, and wants "rarity counted over 2
  commands". The between-two-counts check is gone. Planted `"projects" -> "project"` in DEFAULT_TRANSCRIPTS: caught.
  Planted `except OSError` -> `except KeyError`: caught.
- **index.sessions' floor-edge case did not catch a widened floor.** Reproduced: `24 <=`, `<= 161` and `>= 3` words
  each survived. Added a second talk: 17 qualifying lines plus three decoys (161 characters, 24 characters, three
  words of 25+ characters), each at least `--gap` back; `check` must say "17 of 17" and exit 1. All three plants now
  caught.
- **antigram's bench_selftest did not check the own-signature or cross-match lines.** Reproduced: both plants
  survived. Added "own signature: 1 of 1 distinct" and "cross matches: 0" on the first run, and a run with a second
  incident `zzz qqq --hard` that holds the first: "2 of 2 distinct", "cross matches between incidents: 1" and the
  printed pair. Both plants now caught.
- **budget.meter's `--check` tie was claimed, not tested.** Reproduced: `>` -> `>=` at `budget_meter.py:179`
  survived. Added a `--check` pair whose first request wrote 1500 for 5m and 1500 for 1h: by hand 6401/4921, one
  break. Caught now; the hook's tie plant (`:113`) still caught.
The fixes moved antigram.base's and budget.meter's draws; both were rerun and every new survivor judged (above).

## After the merge with ticket 41, 2026-12-04
Ticket 41 rewrote antigram.base (weighted Jaccard, THRESHOLD 0.38). Its code won the merge. So the antigram numbers
above (17 and 36 of 40, 229 of 295, the line numbers, the K sweep, the floor) describe the old code, not the
merged one.

What happened to this ticket's antigram cases:
- Kept as is: the unreadable `gone.jsonl`, the commented-out incident line, the signature file with no `fired`
  field, and `rm -rf build` / `RM  -rf build` giving one signature "A / B".
- Adapted: the hook as its own process, and `build` from the command line (now 3 signatures, not 1).
- Rewritten: the bench case. The new bench prints no K sweep and no floor. It now checks the counts, the hold-out
  halves, own recall, leave-one-out caught and lost, the HALF B line, and exit 1 when a target fails (both
  targets, and the git target alone).

A planted bug for each kept case fails the merged selftest. One did not: `build` reading "-" as a folder, which is
equivalent (no folder named "-" is read).

New draw on the merged file: `python -B workshop/bench/mutantsGHM.py antigram.base --sample 40` gives 28 of 40 (70%)
over 422 sites. The 12 survivors were not judged. Most are the frozen real df numbers of ticket 41's edge cases.

Found, not fixed: the new bench stops with `max() iterable argument is empty` when incidents.txt has only one
distinct shell command (leave-one-out has no other signature). The bench case uses two incidents for that reason.
