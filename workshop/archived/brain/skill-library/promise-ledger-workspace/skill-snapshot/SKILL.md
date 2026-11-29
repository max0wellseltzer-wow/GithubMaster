---
name: promise-ledger
description: Inward check on my own word - list every commitment I made to Max in a transcript ("I'll ...", "next I ...", "once X finishes, I'll ...", Next steps lists, "say go and I'll ...") and grade each against what I later did - KEPT with a line pointer, NO EVIDENCE (open, with age and compactions crossed) or RELEASED (Max said stop or the condition never came). Use this whenever I am about to end a turn or write a final report, right after a compaction summary, when resuming a long session, or when Max asks "did you do what you said?". Pairs with finish-everything, receipt-report, momentum, promise-ledger and transcript-miner.
---

# promise-ledger

This skill points inward. It does not look at Max's asks (finish-everything does that). It looks at what *I* said I
would do. In session 085faced (115 MB, 8 compactions) I made 467 forward commitments. After a compaction the summary
keeps the task, but my side-promises are often lost: "once the download finishes, I'll rerun...", "I'll report I3/U2
when they land". Those are the ones that silently die. This tool lists them, so the end of a turn closes them on purpose.

## The tool (ships with this skill)

`promise_ledger.py` (pure stdlib, `--selftest` 9/9):

```
python promise_ledger.py ledger <transcript.jsonl>                 # counts + open promises that crossed a compaction
python promise_ledger.py ledger <t.jsonl> --since 24000            # only promises from file line 24000 on (this stretch)
python promise_ledger.py ledger <t.jsonl> --all                    # every promise with verdict and pointer
python promise_ledger.py ledger <t.jsonl> --sample 10 --seed 1     # a random 10 to hand-check precision
python promise_ledger.py ledger <t.jsonl> --json
```

Transcripts are at `~/.claude/projects/<project>/<session>.jsonl`. The tool reads them READ-ONLY and streams them twice,
so a 115 MB file takes about 25 s and very little memory. Only main-thread `user`/`assistant` events count. The
`api-request-blob` copies and the sidechains are skipped, and the compaction summaries (`isCompactSummary`) are counted.

How it decides:
- **Promise**: an ASSISTANT text block outside code fences that matches I'll / I will / I'm going to / next I /
  "once|when|after X, I'll" (deferred) / a bullet under "Next steps:" / "say go and I'll" or "if you want, I'll"
  (conditional). Two kinds are skipped as uncheckable and counted: standing policies ("I'll keep...", "I'll never...",
  "I'll **not**...") and objects with fewer than 2 rare tokens.
- **Key**: up to 6 of the object's rarest tokens (df <= 3% of events, idf-weighted). The object is cut at
  "because / so / rather than / em-dash".
- **KEPT**: a later tool_use input, the head of a tool result, or later assistant text (not itself a promise) carries at
  least 2 key tokens and at least 50% of the key weight. Beyond 300 events it needs 80%. For a conditional, the
  evidence must come after Max's answer.
- **RELEASED**: Max's NEXT message after a conditional did not say go/yes, or a later Max message has a stop word
  (stop / don't / drop / instead / skip ...) and names the object.
- **NO EVIDENCE**: none of the above. The tool reports the promise's age in events and the compactions since.

## Uses and limits

- Before a final report, run it with `--since <first line of this turn or stretch>` and close each open promise:
  do it, say it is dropped, or hand it on. Open promises that crossed a compaction are the main risk.
- This is HEURISTIC token overlap, not meaning. Measured on session 085faced: a hand-check of 10 random verdicts on an
  untouched seed gave 6/10 right. Earlier tuning samples gave 3-4/10. The usual errors are a promise kept under other
  words (a false NO EVIDENCE), a coincidental later match (a false KEPT), and vague promises ("fold that in below")
  that no tool can grade. So treat an open promise as a lead to look at, and never count a KEPT as proof.
- It cannot see work done by a subagent unless the result comes back into the main transcript.
