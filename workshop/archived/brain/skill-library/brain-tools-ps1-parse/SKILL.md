---
name: brain-tools-ps1-parse
description: Parse brain/sleep.ps1, pulse.ps1 and snapshot.ps1 for syntax errors without running them. Use this whenever Max edits a brain script.
---

# brain-tools-ps1-parse

1. Run powershell.exe -NoProfile -Command with the Parser class on each script, reading only.
2. Print the number of parse errors with line numbers.
3. Note a clean parse does not prove the script works.

Parents: windows-port-audit (failures not seen on Linux) x map-vs-territory (claims versus measured) x S4 cheap decider first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.
