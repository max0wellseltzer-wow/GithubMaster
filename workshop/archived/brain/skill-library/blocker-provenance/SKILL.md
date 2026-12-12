---
name: blocker-provenance
description: Every "X waits on Y", "can't until Y", "starts once Y", "blocked by Y" in a report, plan or status table must cite what binds it - a limit from CLAUDE.md's limits that stay (D22, D74, D1), a decision row in DECISIONS.md that is not a removed process rule, an error code at the file:line that refuses, or an explicit [fact: ...] - otherwise it is a suggestion and must not stop work. blocker_lint.py finds every wait/block phrase and fails the uncited ones, flags D-ids that are unknown or about retired rules, and hints which limit covers an uncited one. Use this before sending Max any status, phase table, plan text or "what's left" answer that says something waits; whenever you are about to stop or slow down because of a gate, phase order, pen or protocol; and when Max asks "do we really have to wait?". Companion to periscope (probe past blockers) and rules-binding-audit (audit rule files).
---

# blocker-provenance

Where it came from (session beadd1d3, 2026-10-19). After Max removed all process rules, a status report still said
"Phase 6's new work (the impostor-lab cards GT180-GT183) starts once phase 3 clears" and asked him to keep the PC
awake "until Thursday afternoon". Max: "jesus surely we do not have to wait until thursday to continue building the
software in PLAN.md?" Claude: "No. ... The rule that phase 6 starts after phase 3's exit is one of the process rules
you removed, and nothing else needs the 48 hours." The sibling session wrote the same lesson down: "Proof gates are
SUGGESTED, never required". Memory never-hand-back-a-block says the same.

## Procedure

1. Before a report or plan text goes out: `python blocker_lint.py DRAFT.md --claude-md C:/Autotrade/CLAUDE.md
   --decisions C:/Autotrade/DECISIONS.md`.
2. For each SUGGESTION_AS_BLOCKER: either cite what binds it (D-id, `CODE at file.py:LINE`, `[fact: ...]`), or
   rewrite it as a suggestion ("I suggest X first because ...") and keep working on what it does not touch.
3. RETIRED_RULE or UNKNOWN_D: the cite does not bind any more (or never existed); drop the wait.
4. Re-run until `VERDICT PASS`.

## The tool

```
python blocker_lint.py DRAFT.md --claude-md CLAUDE.md --decisions DECISIONS.md [--json]
python blocker_lint.py --transcript SESSION.jsonl --line N --claude-md ... --decisions ...
python blocker_lint.py --selftest                                   # 12 checks
```

Without `--claude-md` / `--decisions` it reads CLAUDE.md and DECISIONS.md in the current folder if present. The
binding set is read from CLAUDE.md each run (D-ids in a section whose heading says limits / stay); retired terms
come from the parenthesised list in a section whose heading says removed / retired. Pure stdlib, read-only.

## Receipt (real data, 2026-10-19, read-only)

On the real status message (transcript line 27139) that led to Max's "surely we do not have to wait":
```
L11   SUGGESTION_AS_BLOCKER  'starts once': Phase 6's new work (the impostor-lab cards GT180–GT183) starts once phase 3 clears |
       note: looks like a process rule ('Phase'); CLAUDE.md removed those
L12   SUGGESTION_AS_BLOCKER  'only when': | 7 Live gate | NEEDS YOU | your signed §16, only when you want live trading |
       note: HINT: the limit D22 covers this ('§16'); cite it if it is what binds
[blocker-provenance] 2 blocker phrase(s), 2 without a binding cite; binding set ['D1', 'D22', 'D74']; VERDICT FAIL
```
The first is the exact wait Max rejected; the second is real but should say "(D22)". On C:\Autotrade\LIVE_DATA_STATUS.md:
`0 blocker phrase(s) ... VERDICT PASS`.

## Uses and limits

- Phrase-based: a wait worded without one of its phrases (waits on/for/until, can't ... until, only after/once/when,
  starts once/after, gated by, holds back, depends on, have to wait) is not seen; "depends on" also fires on
  harmless technical prose, which then needs a cite or a rewording.
- A cite is checked for existence and retirement, not for relevance: "(D22)" on an unrelated wait passes.
- RETIRED_RULE matches a D row's text against the removed-rules list in CLAUDE.md. A process-rule decision worded
  differently is only warned: citing the real D166 ("phase 6 still starts only after phase 3's exit check") gives
  `CITED` plus `PRE_REMOVAL_PROCESS_RULE? D166 (2026-10-18) mentions 'phase' and predates the 2026-10-19 removal of
  process rules: check it still binds`. Read the row and decide.
