---
name: machine-memory-limit
description: "Max's PC has 3.9 GB RAM and 4 CPUs; full test suites get killed when several builders run; cap concurrency and serialize suites"
metadata:
  node_type: memory
  type: project
  originSessionId: fc6abd15-ed53-4ddf-8a12-90412a3409e1
  modified: 2026-10-09T00:39:21.557Z
---

Max's PC (DESKTOP-VN2M83E) has 3.9 GB RAM and 4 logical CPUs. On 2026-10-07, with 3 Claude sessions and
about 9 builder subagents, free memory sat at 0.3-0.4 GB.
- Claude itself used about 1.3 GB, Brave about 0.4 GB, Defender about 0.3 GB.
- Claude Code reaped a full tv-tests check for low memory before it could record (autotrade-99's run).
- The lab's own rule is "one worker, 4 GB".

**Why:** an out-of-memory kill mid-append could tear a chain, and killed checks waste a pen window.

**How to apply:**
- Keep 3-4 builders running at most.
- Tell builders to run only targeted test files plus tests/test_tests_json.py, with no process pools.
- Run full suites and check.bat / check_all yourself, ONE at a time, as the landing gate.
- Before a long gate, check free memory (`Get-CimInstance Win32_OperatingSystem`) and say what is running.
- Never close Max's browser or Defender. Mention them to Max as optional memory relief.

- 2026-10-08: Claude Code's low-memory reaper killed idle-session background jobs three times (winget, a test
  matrix, a curl download), with about 400-750 MB free. Make long jobs resumable (curl -C -, append results per run).
  Don't restart a reaped job without Max's OK. The opt-out is to start Claude Code with
  CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1; it can't be set from inside a session.

- Since 2026-10-09 the hourly forward tick (Task Scheduler Autotrade\tv-forward-1h) fires at :02. Keep full suites,
  check_all and mutate out of :00-:15 (max-17's request; its first tick took 15 min under a suite). Check
  `date -u` BEFORE starting a heavy run (a77daacc started one at 06:03Z by mistake).

Related: [[run-in-powershell]], [[working-with-max]].
