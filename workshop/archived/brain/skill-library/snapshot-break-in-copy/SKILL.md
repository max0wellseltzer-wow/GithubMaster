---
name: snapshot-break-in-copy
description: Break brain/snapshot.ps1 in a scratch copy in three ways and record how each break shows up. Use this whenever Max asks if the snapshot would fail loudly.
---

# snapshot-break-in-copy

1. Run `grep -nEi 'exit|throw|erroraction|test-path|LASTEXITCODE|param' brain/snapshot.ps1` to see which failures the script checks, then copy it and the files it reads to the scratchpad.
2. In the copy make three edits: a wrong path, an empty source list and a read-only target. Run each with powershell.exe -NoProfile -ExecutionPolicy Bypass -File.
3. Record exit code, output and files written for each, and say which break was silent.

Parents: plant-ledger (planted bugs in temp copy) x chain-reaction-fissile (spread of a fault) x S3 push to the break and study it

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
