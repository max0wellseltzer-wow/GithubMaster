# Trim tournament, 2026-12-18

Max approved installing on GHM's own switchboard the trim kits that the bench favours. His rule: "if its a cost and not
a savings then it needs to go". This note records what each trim kit saves on real transcripts, what was installed,
and what was turned off.

## The measuring stick

`bench/trim_bench.py` replays the tool results in Claude Code transcripts through each kit's own hook code. It grew
out of `scratch/trim_replay.py`. How it measures:

- **Hooks.** It installs each kit into a throwaway git repo and reads the hooks the installer wrote. So the event, the
  matcher and the output field are the kit's own: `updatedToolOutput`, or `updatedMCPToolOutput` for MCP tools.
- **Kit state.** Each kit runs fresh, in its own throwaway repo with its own session id. Earlier replays leave no
  state behind.
- **Real cwd.** trim.paths, trim.shell and trim.quiet are given the transcript's real cwd, because they rewrite paths
  or read files relative to it.
- **Base.** Savings are net of the chain already installed. The base here is trim.pointer: what the model would read
  with pointer alone.
- **What a result costs.** The cost of a result is the bytes the model reads, in three parts:
  - the final output;
  - plus any additionalContext the kit adds;
  - plus the bytes of each **read-back**.
- **Read-backs.** A read-back is a later Read, or `cat`/`sed`/`head`/`tail`/`grep`, of a file that a kit saved (for
  example `scratch/out/<id>.txt`). Its bytes count against the kit that cut.
- **Hidden errors.** An output hides an error when the original has a line matching `error|fail|traceback|exception`
  that the kit's output lacks.
  - "Unseen" means that line also never appears later in the session, by read-back or otherwise.
  - A kit that hides errors loses the tournament.
- **Transcripts with hook output.** A transcript's `toolUseResult` already holds hook-cut output. The bench restores
  the original from `scratch/out/` where trim.pointer saved it.
- **Placements.** Each kit is run with the base in four placements:
  - last-wins, kit after the base;
  - last-wins, kit before the base;
  - piped, kit before the base;
  - piped, kit after the base.

  Today the switchboard runs PostToolUse slots side by side, and the last slot that rewrites wins. Piping would need
  a switchboard change, so it was measured first.

Commands:

    python -B bench/trim_bench.py --selftest
    python -B bench/trim_bench.py tournament --base trim.pointer --corpus LIST --jobs 4
    python -B bench/trim_bench.py chain trim.ansi,trim.paths,trim.pointer,trim.shell --mode last --corpus LIST

**Corpus.** The corpus is 147 transcripts of this machine, frozen as copies so that sessions still writing could not
shift the rows. It has:

- 91 sessions with tool results;
- 1,751 results;
- 3,041,877 bytes as the tools printed them.

## Step 1: selftests

Every trim kit's selftest passed: trim.*, ansi.strip, json.skeleton and trace.frames, both as pieces and as
installers.

- Installers that print `REFUSED: --selftest is not a folder` take a folder, not `--selftest`. That is normal.
- `check_line.py` has no `--selftest`. Its installer's selftest passes (18 cases).

Nothing was broken.

## Step 2: the tournament (base: trim.pointer, which saves 305,013 B alone)

Run on 2026-12-19, after master's own trim.pointer change (signal lines kept from the cut middle) was merged in, with
this branch's read-back guard on top (Step 4). Each figure is net bytes saved over trim.pointer alone. In brackets:
outputs that hid an error line, and how many of those were never seen later. trim.checkline and trim.zipshare hook no
tool output (a check runner and a zip helper), so there is nothing of theirs to replay.

| kit | alone (hid, unseen) | last, after | last, before | pipe, before | pipe, after | touched | read-backs (B) | verdict |
|---|---|---|---|---|---|---|---|---|
| trim.pointer | 305,013 (55, 51) | base | | | | 97 | 27 (68,517) | keep (read-back guard, Step 4) |
| trim.ansi | 5,147 (0, 0) | 5,147 | 5,147 | 5,147 | 5,147 | 7 | 0 | **install** |
| trim.paths | 3,840 (0, 0) | 1,230 | 2,769 | 1,230 | 3,116 | 6 | 0 | **install** (before pointer) |
| trim.shell | 6,305 (0, 0) | 3,134 | 0 | 3,134 | 0 | 1 | 0 | **install** (after pointer) |
| trim.blob | 14,861 (2, 2) | 1,746 | 4,590 | 5,815 | 4,590 | 4 | 0 | not installed: hides unseen errors alone, adds nothing in the chain (−418 B before) |
| trim.chunkptr | 59,540 (22, 0) | 61,472 (17) | 66,173 (14) | 68,886 (17) | 6,875 (0) | 15 | 1 (−128) | not installed: hides errors in every last-wins place |
| trim.headtail | 543,713 (1, 1) | 256,191 (3) | 182,530 (1) | 278,993 (2) | 282,230 (1) | 178 | 16 (29,017) | not installed: overlaps pointer, keeps no copy of the middle it cuts, hides an unseen error |
| trim.novel | 74,812 (19, 0) | 88,016 (14) | 83,298 (12) | 88,016 (14) | 1,383 (0) | 2 | 0 | not installed: hides errors |
| trim.rare | 10,330 (1, 0) | 19,299 (1) | 19,299 (1) | 19,299 (1) | 208 (0) | 1 | 0 | not installed: hides errors |
| trim.search | 13,092 (2, 2) | 13,092 (2) | 13,092 (2) | 13,092 (2) | 13,092 (2) | 3 | 0 | not installed: hides unseen errors |
| ansi.strip | 4,918 (0, 0) | 4,918 | 4,918 | 4,918 | 4,918 | 2 | 0 | not installed: trim.ansi does the same, better |
| trace.frames | 2,829 (1, 0) | 2,829 | 2,829 | 2,829 | 2,829 | 2 | 0 | not a trim kit, so outside this approval: a candidate |
| trim.same | 0 | 0 | 0 | 0 | 0 | 0 | 0 | **turned off**: a cost, no saving |
| trim.diff, trim.echo, trim.generated, trim.install, trim.jsonkeys, trim.predict, trim.quiet, trim.retry, trim.shellonce, json.skeleton | 0 | 0 | 0 | 0 | 0 | 0 | 0 | not installed: saves nothing on this corpus |

Why some kits save nothing:

- **trim.retry** can never fire. A failing command reaches PostToolUseFailure, and trim.retry hooks PostToolUse only.
- **trim.quiet** acts only on a command that passed, and passing checks are short here.
- **trim.same.**
  - The corpus holds no identical repeat of 400 B or more.
  - On 21 newer transcripts it saved 202 B of 3.6 MB.
  - The LEDGER's earlier −11% (213 results) is not reproduced. The likely cause: the old `trim_replay.py` left 85
    `replay-*` state files in `/tmp/ghm-trim-same`, so a second replay saw its own first pass as repeats.

## Step 3: what was installed, and the combined chain

Installed with each kit's own `install.py` onto `.claude/switchboard.json`:

- trim.ansi and trim.paths, their slots moved to just before trim_pointer;
- trim.shell, its slot after trim_pointer (where the installer puts it).

trim.same's three slots (PostToolUse, PreCompact, SessionStart) are `"mode": "off"`. trim.same is also out of
`loadout/stacks/savers.txt`, by Max's rule. Each kit's docstring carries its replay verdict.

The combined chain, last-wins, as the switchboard runs it, over 3,041,877 B:

| chain | saved | each kit's share (saving lost if it is taken out) |
|---|---|---|
| ansi, paths, pointer, shell (installed) | **316,063 B (10.39%)** | ansi 5,147; paths 2,769; pointer 300,771; shell 3,134 |

Against trim.pointer alone (305,013 B), the installed chain saves 11,050 B more. It hides the same 55 error lines
(51 unseen) as pointer alone; the added kits hide none. Piping was measured in Step 2 and gains nothing for the
winners, so the switchboard stays last-wins.

## Step 4: trim.pointer's read-back guard

Each fix below has a selftest case that was red before the fix and green after.

1. **No read-back is cut again.**
   - The trouble: a read of a file trim.pointer saved, like `sed -n 1,3000p scratch/out/toolu_02.txt`, was cut and
     saved again. The model then needed a second read-back to see it. On the corpus this happened to 3 outputs.
   - The fix: `read_back()` matches the saved name as a whole word. A read-back passes whole and is not saved again.
     A neighbour like `toolu_02.txt.bak` is still cut.
2. **A pytest -q tally is kept.** A test squeeze now keeps the bare tally line that pytest -q prints (`3 failed, 10
   passed in 0.2s`).

Master meanwhile added its own keeper of signal lines from the cut middle (`signal()`: exit codes, `Error`,
`Traceback`, `FAIL`, headers, at most 1,500 B). This branch had kept lines matching `error|fail|traceback|exception`
(any case, at most 2,000 B), which brought hidden error lines from 63 to 13. Master's version was kept and this
branch's dropped, so as not to redo master's work. By the bench's case-blind rule master's version still hides 55
(51 never seen later). Open, for Max: widen `SIGNS` to the case-blind words. On the
corpus this branch's case-blind keeper left 13 hidden and cost 32 KB of saving against the bare middle cut (326,813 B
to 294,673 B); master's keeper costs less (305,013 B) and leaves 55.

## Events during the work

- **Layout guard.** It refused Bash commands whose write paths it could not read: a copy loop with variable paths,
  and a write followed by a run in one call. Both were redone as plain calls.
- **dupes.graph guard.** It refused three new function names (`text_of`, `run_chain`, `hook_kits`) as existing or
  reordered names. The bench reuses `compact_drop.block_text` and names the other two `replay_corpus` and
  `hooked_kits`.
- **Permission denied once.** This Bash command was denied:
  `… cut -c1-200; cd /home/user/GithubMaster/.claude/worktrees/agent-abf71435fc387d1ff && git config core.hooksPath`.
  It was not retried.
- **A stray `/tmp/.git`.** An empty git repo at `/tmp/.git`, made 2026-12-18 21:03 by something outside this work,
  makes every temp folder look like part of a git repo.
  - Every selftest of the form "a folder that is not a git repo ..." fails: 13 of 779 in the pre-commit gate.
  - The commits here ran with `TMPDIR=/var/tmp/ghm-abf, later /var/tmp/trim-tmp,` so the gate's temp folders sit outside it.
  - `/tmp/.git` itself is outside the repo and was not removed.
