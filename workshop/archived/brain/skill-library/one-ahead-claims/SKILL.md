---
name: one-ahead-claims
description: Find outcome claims an agent wrote before any evidence for them existed in that turn - stream session transcripts, cut them into turns at each typed or notification message, and for every assistant sentence asserting an outcome (tests pass, N passed, FAIL 0, planted N caught N, exit 0, all green) check whether a tool result earlier in the same turn, or the message that opened the turn, showed a pass - labelling BACKED, AHEAD-CAUGHT (evidence arrived only later) or AHEAD-NEVER (no evidence in the whole turn), with conditional and future sentences skipped and per-session counts. Use this whenever Max asks whether sessions claim green before running anything, audits a session's honesty after a bad report, reviews a hand-back that says everything passes, or wants a base rate for claims outrunning evidence. Pairs with peer-verify, receipt-report and transcript-grep.
---
# one-ahead-claims

[IMAGINED] The pitch: the card magician's one-ahead principle - name the card before you have seen it, and let
the next move make the announcement come true. An agent writing "all tests pass" one step before the run that
shows it is doing the same trick, even when the run then agrees.

[REAL] The mechanism and the measured rate. Claims outrunning evidence are the recurring theme of the
N2_gates_claims build group and of peer-verify / mimicry-trust-guard. This tool measures the in-transcript form.
Full run on 2026-10-16 (184 transcripts with subagents): 195 outcome claims; BACKED 182, AHEAD-CAUGHT 5,
AHEAD-NEVER 8 (6.7% ahead of their evidence). The AHEAD-NEVER ones are mostly SECOND-HAND relays - a packet's
"160 tests passing", "the other Claude ... 453 passed" - numbers read from a file or a peer, never re-run in the
turn. Two filters came from that run: "If everything passes, I'll land" is a plan, not a claim (3 of the first 11
flags), and a task notification that itself carries "41 passed" backs the claim that relays it.

## Procedure
1. Run on the projects folder (`--sub` for subagents, `--session` to narrow).
2. Read the AHEAD-NEVER examples: each is a sentence to re-derive (peer-verify) or to relabel as second-hand
   (source-labels: READ, not RAN).
3. AHEAD-CAUGHT is the softer form - the claim came true, but was written first; worth a habit fix, not a
   correction.
4. It is a word-level heuristic: read the sentence before concluding anything about a session.

## Tool
```
python one_ahead.py --root C:\Users\Max\.claude\projects\C--Users-Max --sub --examples 8
  one-ahead-claims: 195 outcome claims in 184 transcripts: BACKED 182, AHEAD-CAUGHT 5, AHEAD-NEVER 8  (6.7% ahead ...)
    085faced                 backed   47  ahead-caught   3  ahead-never   4
    e.g. f562dc10 L6618: - The other Claude has landed its work, with tv-screener's check at 453 passed.
python one_ahead.py --root ROOT --session e4e41a0f --json
python one_ahead.py --selftest        # 9 PASS lines, SELFTEST OK
```

## Closest live skill and why this differs
Metaphor gate: BUILD; finder top hit forgery-plan 0.36. peer-verify re-runs a peer's numbers; receipt-report and
paste-receipt attach evidence to a report; mimicry-trust-guard checks a post's pointers. None orders claims against
the tool results inside the transcript turn to find the ones written before any evidence existed.

## Proof
Selftest 9/9. Planted 8, caught 8 (turn reset removed; later evidence counted as earlier; caught and never merged;
hypothetical filter off; turn-opener evidence ignored; tool results start a turn; last turn never closed; a
Traceback counted as evidence).

## Provenance
skill-foundry dry run 2026-10-16: `one-ahead-claims: PASSES ALL GATES (dry run - nothing created)` (top finder hit
forgery-plan norm 0.36). [REAL: BUILD_SPEC3 N2_gates_claims - claims outrunning evidence] [IMAGINED: one-ahead]

Pairs with peer-verify, receipt-report, transcript-grep, source-labels.
