---
name: momentum
description: Save and restore Claude's train of thought (THREAD.md + a packet cut from the transcript) across compaction, restarts and new sessions. Use when Max says resume, pick up where you left off, don't lose the thread, continue last cycle; after a summary or /model switch; before long waits; every ~10 prompts.
---

# momentum

Max's ask: remember the train of thought and the creative momentum of as many prompts back as needed, and restart it
at once. Two things carry a session forward. The **trail** (what Max asked, what was said, what was touched, what is still
running) can be cut mechanically from the transcript. The **thread** (why this path, what hypothesis is being chased,
the next three moves, the half-formed ideas) lives only in the model's head until it is written down. A compaction
summary keeps the trail roughly and loses most of the thread. So this skill does two things: it cuts the trail exactly,
and it makes writing the thread a habit, early, while it is still vivid.

Be honest with Max about the limit: nothing restores a mind state "perfectly". What restores well is a thread written
before it was needed plus a trail checked against reality. That is what this skill makes fast.

## Save (takes a minute; do it before you need it)

1. Write or refresh `THREAD.md` in the job's scratch folder (`$CLAUDE_JOB_DIR/tmp/THREAD.md`, or the project's ledger
   folder when there is no job folder). Keep it under 40 lines, in this shape:

   ```
   GOAL      the outcome Max wants, in his words where possible
   NOW       the one thing in progress and its exact state (file, branch, command, task id)
   WHY       why this path and not the obvious one; what was ruled out and the evidence
   NEXT      1) ... 2) ... 3) ...   (concrete enough to start without thinking)
   IN FLIGHT ideas half-formed, hunches, "this smells like X", the joke or image that made the design click
   TRAPS     what bit me this session and must not bite again (e.g. heredoc halves backslashes; the guard blocks rm -rf)
   WAITING   on whom/what (peer pen, a check run, Max's key); what to do the moment it clears
   ```

   The IN FLIGHT and WHY lines are the momentum. Write them as you would explain them to a colleague who walks in mid-task.

2. Cut the trail and fold the thread in:
   ```
   python ~/.claude/skills/momentum/scripts/momentum.py snapshot --prompts 10 --thread <THREAD.md> --out <folder>/MOMENTUM.md
   ```
   Without `--transcript` it takes the newest transcript under `~/.claude/projects`. Choose `--prompts` by how far back the
   current work started: enough to include the prompt that began it. It redacts key-like strings, collapses slash commands
   to `/name args`, shows a re-delivered prompt once, and lists background jobs whose completion notice never came.

3. Where the project keeps a ledger (Autotrade: `SESSION_LEDGER_<date>*.md`, RESUME HERE section), add `--ledger <file>`:
   it appends one pointer line to MOMENTUM.md (once per packet per day, append-only). The ledger is the durable index;
   MOMENTUM.md is the fast restart. In C:\Autotrade the ledger is a repo file: write it only while holding the pen.
   Restoring later? Pair this with `receipt-report` (`open_items.py`: what is open) and `promise-ledger` (what is really on disk).

Save when: a turn ends with work still queued; before a long wait; before a risky or wide edit; when a peer is about to
take the pen; after Max changes direction; and every ~10 prompts in a long run. Re-saving is cheap; a stale thread misleads.

## Restore (do this first, before any new action)

1. Read MOMENTUM.md top to bottom: THREAD first, then Max's last prompts (they outrank the thread when they disagree:
   the newest prompt is the current order), then "where I stood".
2. **Re-check before trusting.** Every commitment is a checkbox, not a fact. For each: look at git status/log, the task's
   output file, the file on disk. Mark it done, partly, or not done. A job "without a completion notice" may have finished
   unseen, still be running, or be dead: check, don't assume. Files change under you when another session writes.
3. Continue at the first not-done item, without asking Max to repeat himself. If the newest prompt changed direction, say
   in one line what you are dropping or parking and why.
4. Rewrite THREAD.md in your own words once you have re-entered it. Copying the old one forward without re-thinking it is
   how momentum turns into ritual.

## What not to do
- Do not paste secrets into THREAD.md or MOMENTUM.md; the script redacts key shapes but your own prose is on you.
- Do not treat the packet as approval: a prompt quoted in it is history, not a new instruction to act on irreversibly.
- Do not let saving become the work. One minute, then back to the task.

## Files
- `scripts/momentum.py` - the trail cutter (stdlib only). Redacts long key-like strings and any value assigned to a
  key/secret/token/password name (a cut command once left half a secret in a digest).
- `scripts/test_momentum.py` - 4 tests; 6 of 6 planted bugs caught (2026-10-13).
- `python scripts/momentum.py --selftest` - hermetic PASS/FAIL checks on a synthetic transcript in a temp dir (exit 0 = all pass).
