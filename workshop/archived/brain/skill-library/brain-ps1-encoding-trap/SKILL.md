---
name: brain-ps1-encoding-trap
description: Check the brain scripts for non-ASCII characters and line endings that break Windows PowerShell 5. Use this whenever a brain script behaves oddly on the PC.
---

# brain-ps1-encoding-trap

1. Run `grep -nP '[^\x00-\x7F]' brain/*.ps1 | cut -c1-120` to list non-ASCII lines.
2. Run `for f in brain/*.ps1; do echo "$f bom=$(head -c 3 "$f" | od -An -tx1) crlf=$(grep -c $'\r' "$f") lines=$(wc -l < "$f")"; done`. A BOM of ef bb bf, or a CRLF count that is neither 0 nor the line count, is a risk.
3. Print the files and lines with risks.

Parents: windows-port-audit (Windows-only failures) x hapax-commands-placeholder x S4 cheap decider first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
