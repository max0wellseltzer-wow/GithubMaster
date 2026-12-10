BET: release-notes-checklist     date: 2026-11-20
failed:    3 of 5 release-note runs omitted the breaking-changes section (failures.txt)
cause:     the skill never asks for breaking changes
fix:       checklist step: list every breaking change, or write "none"
level:     text
measure:   the same 5 prompts (p1 to p5), with and without the skill, 1 run each
pass line: with-skill passes 4 of 5 prompts, baseline 2 of 5 or less
fixes:     p1,p2,p3
risks:     p5
variants:  1
