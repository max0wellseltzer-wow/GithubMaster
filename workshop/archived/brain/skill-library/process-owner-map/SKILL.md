---
name: process-owner-map
description: List the running python (or any) processes with pid, parent, memory, start time and masked command line, and attribute each one to an owner by walking its parent chain - PEN-HOLDER (the open writer-pen claim's pid), SCHEDULED-TASK (under the Task Scheduler), SESSION with the Claude Code session pid, ORPHAN (parent gone or pid reused) or OTHER - with free RAM and memory per owner. Never ends or signals a process. Use this whenever Max asks what is running, whose python is eating the memory, whether the nightly or a background job is still alive, why free RAM is low before starting a builder, or a session is about to run Get-Process, tasklist or Win32_Process by hand. Pairs with memory-gate, long-job and session-roster.
---
# process-owner-map

## The problem
About 190 process-listing commands in 5 sessions (unbuilt/UNNAMED_FOUND.md #5: 4443f5bc L461/761/837, d7d9593f
L901/972, e4e41a0f L1108/1821 reading ParentProcessId by hand, 085faced L14690/25954). Each one listed processes
but none said whose they were - and on a 3.9 GB machine shared by up to four sessions plus the nightly, "whose
python is that" decides whether to wait, to ask, or to start. long-job's `is_stuck.py` needs a known pid,
`tools/jobs.py` and memory-gate give CPU/RAM, session-roster lists sessions not processes.
The first live run (2026-10-16 09:08Z) showed free RAM 316 MB of 3967 MB and an `intraday_runner.py` started
05:06Z still alive under session 11184 - four hours old, owned by a session's background shell, not the scheduler.

## Procedure
1. Run it (default: processes whose NAME matches python). `--cmd REGEX` narrows by command line, `--all` shows
   everything, `--pen-chain` points at the writer chain so the pen holder's process is named.
2. Read the free-RAM line first (machine-memory-limit: cap builders at 3-4).
3. Read owners: SESSION:<pid> is a Claude session's child (yours or a peer's - compare with your own shell's
   parent); SCHEDULED-TASK is the nightly/forward job; ORPHAN nobody will reap; PEN-HOLDER is the writer.
4. Act through the owner, not the process: ask the session (mailbox-post), wait (memory-gate), or tell Max.
   This skill never ends a process; an orphan worth stopping is reported to Max with its pid.
5. `--save snap.json` keeps a masked snapshot; `--from snap.json` re-reads it offline (commons-grazing reads a
   series of these).

## Tool
```
python owner_map.py --pen-chain C:\Autotrade\shared\writer.chain.jsonl
  process-owner-map: free RAM 316 MB of 3967 MB (8%)   pen pid: none
       pid   ppid     MB  started (UTC)        owner             command
      6140   5024      1  2026-10-16T05:06:59  SESSION:11184     ...python.exe -B intraday_runner.py
    owner SESSION:11184            4 processes      43 MB
python owner_map.py --cmd refresh_cache          # is the nightly's python alive, and under the scheduler?
python owner_map.py --selftest                   # 17 PASS lines, SELFTEST OK
```
Live data: `Get-CimInstance Win32_Process / Win32_OperatingSystem` on Windows, `ps` elsewhere.

## Proof
Selftest 17/17 (including "the source holds no process-ending call"). Planted 10, caught 10 (pen not checked;
pid reuse ignored; orphan when any ancestor is gone; Schedule svchost not recognised; mask off; ascending sort;
released pen still held; --match reads the command line; session check skipped; a session's own process left to its launcher - added after the first live run showed the claude processes as OTHER:cmd.exe).

## Provenance
skill-foundry dry run 2026-10-16: `process-owner-map: PASSES ALL GATES (dry run - nothing created)` (top finder
hit running-guard norm 0.27). [REAL: unbuilt/UNNAMED_FOUND.md #5 - about 190 process-listing commands in 5 sessions]

Pairs with memory-gate, long-job, session-roster, writer-pen, scheduled-run-forensics, commons-grazing.
