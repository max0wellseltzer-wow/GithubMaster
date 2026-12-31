Sharpen the guards' selftests. Measured now:
{{BEFORE}}

Targets:
{{TARGETS}}
Caps: {{CAPS}}. Report: {{REPORT}}.

What I already found, so you do not re-read it:
- The run of 2026-12-31 went from 275 to 332 of 336 planted faults noticed. The pieces it lists as weak are not weak any more.
- The 4 left are left on purpose, each with its reason in workshop/agents/reports/sharpen.md: `guard.running` early 80,
  `guard.fence` early 63, `rebuild.judge` number 176, `guard.shortcut` number 106. No test of behaviour can tell them apart.
- So look for new faults only: `python -B workshop/research/2026-12-26_wave-system/forged.py` names what it plants, and a guard
  added since then is the likely place.
- A guard's piece and its installed copy in .claude/ must be the same bytes: say in the report which copies need syncing.
