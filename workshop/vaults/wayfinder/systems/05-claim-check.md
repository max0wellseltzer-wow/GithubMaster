type: prototype
status: closed 2026-12-13
blocked-by: none

## Question

Build the claim checker: hookkit.ask pulls each number and pass/fail claim from a final reply; code checks each against the session's tool output and says which are unbacked

Evidence: 2026-12-04_DxZa9Wnu.md: 41 of 186 claims refuted when recomputed; a stop hook flagged claims made without
running checks (2026-12-05_TfzWn69i.md). Build on .claude/skills/is-it-working/working.py. Answer: a Stop-hook or
command that takes the last reply and the transcript's tool results; hookkit.ask lists each claim (numbers, "passes",
"pushed", file names); code finds each in a tool output or marks it UNBACKED. Check: precision on 20 replies hand-
marked.

## Resolution

Built as a fourth sibling of the claims family, not a new system: loadout/checks/claims/claims.numbers
(claims.tests checks "tests pass", claims.files "I created x", claims.answers the owner's questions; numbers had no
check). No model was needed: a figure is backed when any user-side row of the session (tool result, helper hand-back,
mid-turn message, notice, the person's words) shows the same number; the session's own words and compaction summaries
never back it; hedged figures ("about N"), code, dates, refs and ranges are left alone.
Proof: `python -B loadout/checks/claims/claims.numbers/install.py --selftest` -> CLAIMS NUMBERS OK (16 cases).
Calibrated on session 47f50522's own transcript (2026-12-13): 36 replies, 32 measured-looking figures, 2 sent back;
one a real slip ("192 cards" said before any output showed 192: it was worked out as 201 - 9). First run flagged 22,
all hand-backs and ranges; both fixed. In stack `systems`. Not yet: a bench row (wave 5), hookkit.ask for figures that
are arithmetic on backed ones (only if the false-positive rate on more sessions says so).
