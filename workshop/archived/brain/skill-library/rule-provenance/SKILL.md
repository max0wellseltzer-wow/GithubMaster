---
name: rule-provenance
description: For every rule line in a rules file (CLAUDE.md, DECISIONS.md, AGENTS.md), find where it came from - the message Max typed that best matches it (session id, date, quote) or, if nothing he typed matches, the injected or peer text that does (system-reminders, hook output, ruflo / WHISPER boxes, agent messages) - and mark it MAX, INJECTED? or NONE. Compaction summaries, CLAUDE.md loads, file reads and skill bodies only echo the file, so they are skipped. Use this whenever Max asks "where did this rule come from", "did I ever say that", when a rule nobody remembers shows up, after rule-edit-gate flags something, or before retiring or rewording a rule (retire-a-rule). Reads only; changing a rule still needs Max's yes.
---

# rule-provenance

## The problem
2026-10-26: rules were added to CLAUDE.md across several sessions, some reworded by Claude, while ruflo's
"GOLDEN RULE / 54 agents" box kept injecting rule-shaped text into every session. Nobody could say quickly which
lines Max had really asked for. rule-edit-gate stops new unapproved rules; this checks the ones already there.

## Procedure
1. `python provenance.py C:/Users/Max/.claude/CLAUDE.md --days 30` (add `--project C--Users-Max` to narrow it).
2. MAX: the quote is printed - read it and check it really says the rule.
3. INJECTED?: open the quoted session. A peer or task message that QUOTES the rule is not an origin; a ruflo/hook
   box that WROTE it is. Show Max the second kind.
4. NONE: tell Max the rule has no source in the window; widen `--days` before saying it has none at all.

## Proof
`--selftest` 4/4 PASS (Max's words -> MAX with session id; ruflo text -> INJECTED?; no source -> NONE; compaction
summary and skill body skipped). Live 2026-10-27 on global CLAUDE.md, 4 days, 60 transcripts: "Proof gates..." MAX
1.00 (22b0013f, 10-26); "Never add or change a rule..." MAX (cda4f400); 4 NONE; 3 INJECTED? that are peer/task
messages quoting the rule (step 3).

## Limits
Word overlap, not meaning: a rule Claude reworded from Max's words scores low and may show NONE. A reply Max
pasted back into the chat counts as his typing. Score is per 600-character window; 0.5 is the bar.
