---
name: rule-text-locator
description: Find the rule-like text inside plans and docs - every line with a binding modal (must, shall, required, forbidden), a prohibition (never, do not, may not), an order gate (only after, not until, until GTnn lands, gated on, waits for) or an always - with file:line, its section, and whether it binds the EXECUTOR (PROCESS - an actor word or an imperative) or describes the software (SPEC - "the function must return ..."), ignoring quoted words, backticks and code; plus a per-section table showing which sections already carry a banner (WARNING TO FUTURE INSTANCES / suggestions, not rules) and which still hold unbannered process rules; and a lint that fails a "suggestions, not rules" file for every binding word outside quotes, with a softer wording. Use this whenever Max removes or suspends rules and the plans still speak in rules, before handing a plan or a suggestions file to another instance, when he asks which parts of a plan are rules, when writing SUGGESTIONS_FOR_THE_EXECUTOR-style files, and when a session stops because "the plan says phase 6 only after phase 3". Companion to rules-binding-audit (which audits the rule FILES - CLAUDE.md, DESIGN_RULES - not plans) and blocker-provenance.
---

# rule-text-locator

From the 2026-10-19 session (skill-mine report, candidate #15). Max (L19269): "remove all the rules you are
operating under", then: "you can not handle constructing our rules of execution sadly, I will however allow you to
make suggestions". Claude then hand-built the line references for SUGGESTIONS_FOR_THE_EXECUTOR (L28543), and the
sibling session hand-placed "WARNING TO FUTURE INSTANCES" banners around each rule-like section of PLAN.md. Both are
mechanical searches. rules-binding-audit covers rule files, not plans; this skill extends the search to plans and
keeps suggestion files honest.

## Procedure

1. Map: `python rule_locator.py scan C:/Autotrade/plans/PLAN.md --sections`. Each row: line range, PROCESS count,
   how many PROCESS lines no banner covers (a banner covers the rest of its section below it), SPEC count, BANNERED
   or not. The last line counts sections that still hold uncovered PROCESS rules.
2. Detail: `python rule_locator.py scan <file>` lists the PROCESS lines (add `--all` for SPEC). Hand Max the list
   to strike, or banner the section (additions only: additions-only-splice), never silently rewrite his plan.
3. Suggestions file: `python rule_locator.py lint SUGGESTIONS.md` must print `0 binding lines`. Reword each hit
   with the suggested softer form, or quote the source's words if the strength is the source's, not yours.

## The tool

```
python rule_locator.py scan FILE [FILE ...] [--all] [--sections] [--json] [--show 60]
python rule_locator.py lint SUGGESTIONS.md [--json]
python rule_locator.py --selftest                     # 8 checks
```

Pure stdlib, read-only. Quotes are blanked across line breaks (a quote of Max may wrap), so quoting a rule is never
counted as making one. A line that is itself a banner or a disclaimer ("Suggestions, not rules", "removed by Max")
is class BANNER, not a rule. Exit 1 from `lint` on any binding line.

## Receipt (real run, 2026-10-19, read-only)

```
scan plans/PLAN.md:            RULE_TEXT PLAN.md: 49 PROCESS, 262 SPEC (328 lines with rule words)
scan plans/PLAN.md --sections: SECTIONS PLAN.md: 125 with rule words, 36 with PROCESS rules no banner covers (42 lines)
  PLAN.md:57-111  process 1  unbannered 0  spec 4  BANNERED 0. The phase spine (the two PLAN.md files, combined; ...)
  PLAN.md:3375-3429  process 2  unbannered 2  spec 6  25.7 Choosing and running phase 3's CONFIRM card
scan detail: PLAN.md:86  PROCESS ORDER  [0. The phase spine] ... Phase 6 still starts only after phase 3's exit check is met.
lint plans/SUGGESTIONS_FOR_THE_EXECUTOR_2026-10-19.md:
  BINDING ...:42  (never -> avoid)  8. **Run long checks in the background and chain them; never two heavy jobs at once**
  BINDING ...:43  (do not -> avoid)  ... do not edit a project while its own check runs.
  BINDING ...:58  (never -> avoid)  13. ... Never one question at a time.
  LINT SUGGESTIONS_FOR_THE_EXECUTOR_2026-10-19.md: 3 binding lines
```

PLAN.md:86 is the sentence that, per the session (L27240/L27260), made Claude wait for phase 3's exit; the sibling
session's banner at PLAN.md:82 now covers it (unbannered 0 for §0). The 36 sections listed with unbannered PROCESS
lines (§25.7, §25.10, GT121 ...) are the ones nobody has bannered yet.

## Uses and limits

- PROCESS vs SPEC is a heuristic: actor words (you, Claude, instance, executor, session, agents, we, builder),
  an imperative at the start of an item ("Never ...", "Do not ...", "Always ...", "Only ..."), or any order gate.
  Prose like "the AN agents ... were never written" can still read as PROCESS; read the list, do not bulk-edit it.
- Order gates between cards ("Part B lands only after GT59") are PROCESS by design: after the rules were removed
  they are suggestions about order unless code enforces them (blocker-provenance checks that).
- It never edits a file; banners and rewording are Max's call or an additions-only splice.
