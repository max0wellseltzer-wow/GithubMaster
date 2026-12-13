type: prototype
status: open
blocked-by: none

## Question

Build the claim checker: hookkit.ask pulls each number and pass/fail claim from a final reply; code checks each against the session's tool output and says which are unbacked

Evidence: 2026-12-04_DxZa9Wnu.md: 41 of 186 claims refuted when recomputed; a stop hook flagged claims made without
running checks (2026-12-05_TfzWn69i.md). Build on .claude/skills/is-it-working/working.py. Answer: a Stop-hook or
command that takes the last reply and the transcript's tool results; hookkit.ask lists each claim (numbers, "passes",
"pushed", file names); code finds each in a tool output or marks it UNBACKED. Check: precision on 20 replies hand-
marked.
