type: task
status: open
blocked-by: none

## Question

Build the PC command builder (code only): steps in, single-line PowerShell blocks out, each checking its folder first

Evidence: 34 cards gave Max PC commands; several broke (Unix cp in cmd, run from C:\Users\Max, multi-line pastes
cut: 2026-11-25_Kj9uxzQi.md, 2026-11-19_UiupVGde.md). Answer: `pc <folder> <step>...` prints one PowerShell line per
step, each starting `Set-Location <folder>; if (-not (Test-Path .git)) { throw 'wrong folder' };`. No model. Look
first: loadout/kits/guide/ (guide.steps) so it is not a second steps-writer.
