---
name: promise-ledger
description: List every promise I made to Max in a session transcript ("I'll ...", "once X finishes, I'll ...", bullets under Next steps, "say go and I'll ...") and grade each against what I later did - KEPT with a line pointer, NO EVIDENCE (open, with age and compactions crossed), RELEASED (Max said stop or the condition never came) or UNCHECKABLE; its --offers mode grades my soft offers ("could also", "want me to", Optional rows) as DECLINED, TAKEN, DONE-UNASKED or OPEN and ranks the open ones into a queue; concede.py checks that a reply to criticism gives one ACCEPT or REJECT verdict with evidence per point instead of a blanket concession; interrupted_check.py reads the disk (git state, half-merges, left-behind mutants, part files) for what really happened after a "Request interrupted by user" notice. Use this whenever I am about to end a turn or write a final report, right after a compaction summary, when resuming a long session, when Max asks "did you do what you said?", says "complete all penwork you suggest" or "confront the open queue", answers criticism with "you're right about everything", or interrupts a tool call. Not for Max's own asks and whether each is DONE (use finish-everything), and not for the transcript-wide sweep of everything still open (use open-steps-sweep). Pairs with receipt-report, momentum and transcript-miner.
---

# promise-ledger

This skill points inward. It does not look at Max's asks (finish-everything does that). It looks at what *I* said I
would do. In session 085faced (115 MB, 8 compactions) I made 475 forward commitments. After a compaction the summary
keeps the task, but my side-promises are often lost: "once the download finishes, I'll rerun...", "I'll report I3/U2
when they land". Those are the ones that silently die. This tool lists them, so the end of a turn closes them on purpose.

## The tool (ships with this skill)

`promise_ledger.py` (pure stdlib, `--selftest` 12/12):

```
python promise_ledger.py ledger <transcript.jsonl>                 # counts + open promises that crossed a compaction
python promise_ledger.py ledger <t.jsonl> --since 24000            # only promises from file line 24000 on (this stretch)
python promise_ledger.py ledger <t.jsonl> --all                    # every promise with verdict, rule and pointer
python promise_ledger.py ledger <t.jsonl> --sample 10 --seed 1     # a random 10 to hand-check precision
python promise_ledger.py ledger <t.jsonl> --turns 5                # evidence window: Max's next N messages (default 5)
python promise_ledger.py ledger <t.jsonl> --json
```

Transcripts are at `~/.claude/projects/<project>/<session>.jsonl`. The tool reads them READ-ONLY and streams them twice,
so a 115 MB file takes about 25 s and very little memory. Only main-thread `user`/`assistant` events count. The
`api-request-blob` copies and the sidechains are skipped, and the compaction summaries (`isCompactSummary`) are counted.
Peer-session messages, idle notices, task notifications and skill loads are not Max.

How it decides:
- **Promise**: an ASSISTANT text block outside code fences that matches I'll / I will / I'm going to / next I /
  "once|when|after X, I'll" (deferred) / a bullet under "Next steps:" / "say go and I'll" or "if you want, I'll"
  (conditional).
- **UNCHECKABLE**: standing policies ("From now on I'll ...", "I'll only / be / keep / never ..."), embedded clauses
  ("what I'll build", "how hard I'll push"), and objects with fewer than 2 rare tokens and no file or backticked name.
- **Key**: up to 6 of the object's rarest tokens (df <= 3% of events, idf-weighted), plus its file names and backticked
  names. The object is cut at "because / so / rather than"; em-dash and parenthesis specifics are kept.
- **Window**: evidence counts only after the promise (or after Max's answer, for a conditional) and before Max's 5th
  next message (a compaction counts as one).
- **KEPT**, and `why` names the rule: `[words]` ONE unit (one tool_use input, one sentence of later text, one line of a
  tool result) carries at least 2 key tokens and 50% of the key weight; `[name]` a rare file name or backticked name
  from the promise appears in a later tool call; `[same turn]` an immediate promise (no when/once/after) and one of
  its next 5 tool calls in the same turn share one rare word.
- **RELEASED**: Max's NEXT message after a conditional did not say go/yes, or a short Max message in the window has a
  stop word (stop / don't / drop / instead / skip ...) and names the object in the SAME sentence. Pastes are ignored.
- **NO EVIDENCE**: none of the above. The tool reports the promise's age in events and the compactions since.

## Measured precision (session 085faced, 2026-10-16)

Gold set: 40 promises, seeded and stratified over the old verdicts, hand-labelled blind from the transcript; tuned on
25, tested once on a 15-item holdout. Gold labels came out KEPT 33 / RELEASED 3 / UNCLEAR 4 / NOT-KEPT 0. Workspace:
`../promise-ledger-workspace/` (`gold.jsonl`, `iteration-1/benchmark.md`, `iteration-2/benchmark.md`).

| | old | this version |
|---|---|---|
| accuracy, train (n=22 definite) | 0.36 | 0.82 |
| accuracy, holdout (n=14 definite) | 0.36 | 0.86 |
| KEPT precision | 13/16 = 0.81 | 29/29 = 1.00 |
| KEPT recall | 13/33 = 0.39 | 29/33 = 0.88 |
| RELEASED precision | 0/8 | 1/1 |
| UNCHECKABLE precision (vs gold UNCLEAR) | none issued | 4/4 |
| NO EVIDENCE precision | 0/16 | 0/6 |
| coincidence null: KEPT on a random other object | 0.38 | 0.22 |

## Uses and limits

- Before a final report, run it with `--since <first line of this turn or stretch>` and close each open promise:
  do it, say it is dropped, or hand it on. Open promises that crossed a compaction are the main risk.
- This is HEURISTIC token overlap, not meaning. NO EVIDENCE was wrong on all 6 gold items it hit: in that session
  almost every promise was kept, under other words (a SendMessage for "push the takeaways to the siblings") or many
  tool calls later. Treat an open promise as a lead to look at.
- The gold set has no truly open promise, so it cannot show false KEPTs. The coincidence null can: about 1 in 5
  promises would be "kept" by a random object, mostly through the `[same turn]` rule. Never count a KEPT as proof; 3
  of 29 right KEPTs still pointed at the wrong line.
- Conditions that never came in unusual words ("Name the one goal and I'll pin it", a probe killed by a restart) show
  as NO EVIDENCE, not RELEASED.
- It cannot see work done by a subagent unless the result comes back into the main transcript.

## Offers mode (merged from offer-backlog, added 2026-10-16)

Max's asks "yes complete all penwork you slightly suggest" (typed 4 times), "proceed with the tasks still remaining to
you" and "confront the open que and various remaining tasks we postponed" need the list of things I only *offered*.
Offers are different from the firm promises above, so they get their own extractor. Grading uses the same matcher.

```
python promise_ledger.py ledger <t.jsonl> --offers                 # counts + the ranked do-next queue (top 20)
python promise_ledger.py ledger <t.jsonl> --offers --since 24000 --top 40
python promise_ledger.py ledger <t.jsonl> --offers --json          # every offer with its grade, plus the queue
```

- **Offer**: an ASSISTANT sentence with "could also / I can also / want me to / would you like me to / shall I /
  if you like|want|prefer / happy to / optional(ly) / offered earlier / worth doing next", or a bullet under an
  "Optional...:" / "Next...:" / "Follow-ups:" header.
- **DECLINED**: the ledger's RELEASED logic (a stop word and the object in one short Max sentence), plus Max's NEXT
  message opening with a bare no / nope / skip / don't / not now.
- **TAKEN**: Max's NEXT message said yes/go and the ledger's KEPT evidence comes after it.
- **DONE-UNASKED**: KEPT evidence with no yes before it.
- **OPEN**: none of these. **VAGUE** offers (fewer than 2 rare tokens, no name) are left out.
- **Queue**: offers of the same thing (a shared file/backticked name, or half of the smaller key) are one group, and
  the group's LATEST offer decides whether it is still open. Ranked by times offered, then recency, then specificity
  (names count double).
- Same limits as the ledger. Offers have no same-turn rule, so work done in other words or after Max's 5th next
  message stays OPEN. Read each queue row before acting on it.

## per-criticism ACCEPT or REJECT verdicts with evidence instead of blanket concessions (merged from concession-audit)

Controlled Fire, sec. 10: *"When conceding under criticism, check each concession separately. Over-correction that surrenders sound work alongside flawed work is itself an error and must be caught."* There are two opposite failures under pressure: defending everything, or folding on everything. Both skip the actual work of judging each point.

### The tool (ships with this skill)

`concede.py` - pure stdlib, selftest 6/6:

```
from concede import audit
audit(criticisms={"c1": "why so many wasteful tests?", "c2": "..."},
      verdicts={"c1": {"verdict": "accept", "evidence": "28 tests on 1 day of data", "fix": "rule saved"},
                "c2": {"verdict": "reject", "evidence": "timed at 9 min"}},
      retracted=["..."], reply_text=draft)            # -> ok, issues, counts
```

### Uses and limits

It checks the structure of a reply: one verdict per point, evidence, named fixes, no blanket text, no retraction outside what was criticised. Whether a rejection is *right* is still yours to defend with evidence. Accepting a criticism that's fair is the point; this only stops the collateral damage.

## after an interruption, re-check the disk for what really happened before claiming it (merged from interrupted-truth)

2026-10-12: a multi-step shell command was interrupted and reported "the new_string was NOT written". The edits had in
fact landed in the scratch clone (two files changed, the tests ran green afterwards). Another day a killed mutation run
left planted mutants inside tv_core source. Trusting the message would have meant redoing work - or shipping a mutant.

### Do this first (one minute, read-only)
1. `git status --short` and `git diff --stat` in every repo or clone the interrupted step touched.
2. Look for half-states: a cherry-pick or merge in progress (`git status` says so), `*.part` files, a planted-bug
   runner's target file differing from its saved original, lock files, a pen claim still held by you
   (`python -m tv_core.writer status`).
3. Background tasks started by the interrupted turn: check their output files; a job may still be running.
4. Compare with what the step was meant to do. Name each piece: LANDED, PARTLY, NOT RUN.

### Then
- Say in one line what you found ("the edits landed; tests not run yet") and continue from the true state.
- If Max interrupted to redirect, do the new ask; park the old step with its true state in the thread/ledger.
- If something unsafe was left behind (a mutant in source, a held pen, a half-merge), undo it first: restore the file
  from its saved copy or `git show HEAD:path > path`, `cherry-pick --abort`, release the pen.
- Never re-run a destructive or outward step (push, post, delete) just because the message said it did not happen:
  check the remote first (`git ls-remote`, the issue page).

### The tool (ships with this skill)
```
python interrupted_check.py --repo <clone> <file> [<file> ...]   # per-file facts, repo half-states, VERDICT
python interrupted_check.py --selftest
```
```python
from interrupted_check import file_facts, repo_half_states, verdict
file_facts(path, repo=clone, original=saved_copy)   # exists/size/mtime/sha256, git state, SAME/DIFFERS
```
Read-only: for each file the step was meant to change it reports existence, size, mtime, sha256 and git state
(committed / modified / staged / untracked / deleted), flags a file that DIFFERS from its saved original (a left-behind
mutant), lists repo half-states (merge / cherry-pick / revert / rebase in progress, index.lock, `*.part` files), and names
the step LANDED / PARTLY / NOT RUN. The pen check (`python -m tv_core.writer status`) stays the in-repo step.
