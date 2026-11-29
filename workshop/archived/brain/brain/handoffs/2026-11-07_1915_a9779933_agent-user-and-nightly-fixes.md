# Handoff: the agent user is live, the nightly's three failures are fixed, D207 settled (session a9779933, 2026-11-07)
Status: OPEN
Continues: 2026-11-06_2055_a9779933_versions-and-records.md

## What landed today (all on main, f5d0d6ab; PRs #111, #112, #113, #118, #120, #121, each merged by Max)
- #111: every point of the 2026-11-07 review, one commit each (phase 3's real status, two-value spread costs, the key
  probe, `.github/workflows/fast.yml`, `card_audit.py --verify`, ask.py ranking and cache, doubt's explained gaps, the
  pulse's file-based nightly test, the runner's freshness NOTE).
- #112: D207 settled. It is the AMP MT5 demo adapter Max approved ("yes its permited amp can begin") and resealed
  under; `doubt.py` counts Max's own reseal words as its explanation. **Do not ask Max about D207 again.**
- #112, #113, #118: a separate Windows user, `autotrade-agent`, runs every agent-written check
  (`tools/agent_user.ps1`, `tools/run_as_agent.ps1`, `tools/wave_report.py`). **Max's `-Check` on the PC read
  AGENT USER OK**: it cannot read his registry (his keys) or his user folder, and cannot write the repo top level,
  tools, tools\hooks, plans, factory, brain, .git\hooks, tv-exec\exec, tv-core or tv-tests. The write block ran as a
  one-time SYSTEM task (the foreground version took hours and was closed half-way).
- #120, #121: the PC's first scheduled nightly (2026-11-07) failed three steps; all three are fixed:
  `versions` (WinError 206: too many file names on one git command line), `anchor-witness` and `refresh-cache`
  ("No module named tv_core / pynecore": `-I` hid the per-user site-packages, since Python is installed for all
  users). All 22 nightly Python steps now run with `-E -P` (still no PYTHON* variables, still no current folder on
  sys.path). Max pulled f5d0d6ab on the PC.

## Exact next step
1. 2026-11-08 10:00Z (a check-in is scheduled): read origin/main for the Sunday record night's commits: a
   "Versions registry ... (tools/versions.py nightly)" commit, a new line in `shared/anchors.chain.jsonl`, a
   "Records backup" commit, and AutoTradeGIT `mirror/main` equal to main. Report each to Max in plain words.
2. Tuesday 2026-11-10 02:00 local is the first full data night with the `-E -P` fix. If a step fails, the error is in
   `C:\Autotrade\data\nightly\nightly_console.log`; ask Max for
   `powershell -Command "Select-String -Path C:\Autotrade\data\nightly\nightly_console.log -Pattern '<step>\s+exit' -Context 30,0 | Select-Object -Last 1"`.
3. The next build card is GT45 (tv-blend). This session could not attach tv-blend; Max must say "add tv-blend".

## Mistakes this session made, so the next one does not repeat them
- Said step 4 of the agent-user setup would take "a few minutes"; it walks every file under C:\Autotrade (40 GB of
  data) and took hours. Count files before promising a time.
- A `-Check` with one top-level write probe read OK while deep folders were still writable. Probe where it matters.
- Guessed new PR numbers twice when subscribing; read the number from the create result.
- `-I` was used for "safety" in the nightly without checking where the PC installs packages.

## Only Max can do
- Add tv-blend to a session ("add tv-blend and build GT45").
- Arm the outside guard: `python tools/outside_guard.py arm --by max --words "..."`.
- Rulings still open: #101's compaction (copy beside, ruled), #97's 5-day bar staleness.
