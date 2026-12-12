# Handoff: anchor and bus-react fixed, submodules were stale, outside guard armed (session 012R3Cna, 2026-11-13)
Status: OPEN
Continues: 2026-11-07_1915_a9779933_agent-user-and-nightly-fixes.md

## What landed (all merged by Max, `fast` green on each)
- Autotrade #124: `tools/bus.py` REACTIONS ran `-I` (missed by #120/#121); score_report.py could not import tv_core,
  so `bus-react` failed 2026-11-10..12. Now `-E -P`; test reads REACTIONS by ast (no tv_core needed).
- Autotrade-tv-core #6 + Autotrade #125: `anchor.chain_files()` took the FOLDER
  `ALL_PLANS_2026-10-28/versions/Autotrade/CLAIMS.chain.jsonl` for a chain (Windows: PermissionError), so
  `anchor-witness` failed every night since 2026-11-08. Last anchor on GitHub is still seq 18, 2026-10-31.
  Now files only; root pins tv-core 8ac8a161.

## Found on the PC (Max's output, 2026-11-13 ~00:05Z)
- The PC's submodules were never updated after pulls: tv-core sat at 6178b5f (2026-11-01), tv-screener on an archive
  wip branch (58d12089), tv-tests and tv-blend behind. The nightly ran that old code. Max ran `git submodule update`;
  all now at main's pins. Tell Max to pull with `git pull; git submodule update` every time.
- Outside guard ARMED: entry 3 by max 2026-11-13T00:09:48Z, `check --strict` = GUARD OK, `where` = not writable.
  Max was asked to set AUTOTRADE_GUARD_STRICT=1 (user env); unconfirmed.

## Exact next step
1. 2026-11-13 nightly: read shared/bus.chain.jsonl (pushed by the Records backup commit) for `anchor-witness` and
   `bus-react` exit 0, and a new line (seq 19) in shared/anchors.chain.jsonl. Note: the night's last steps
   (backup-records onward) only show up in the NEXT night's backup.
2. fill-profile / fill-facts: api.nasdaq.com returns 403 since 2026-11-11. Do NOT spoof headers (limit 6). Needs Max:
   replace the source or accept stale profile/earnings.
3. Next build card: GT45/47/48 are LANDED (tv-blend 71fa51e); the 11-07 handoff's "next is GT45" was stale. Open
   phase-3 cards: GT160 (root + tv-core, recommended), GT123 (tv-core + tv-tests), GT177, GT121.

## Still Max's
- Rulings on #41: #101 (compactor: agent recommends do not run, keep the tool), #97 (runner.toml symbols for the
  2h/4h plans; 5-day staleness for crypto 4h). Offered to post his words verbatim if he types them in chat.

## Mistakes, so the next session does not repeat them
- Trusted the previous handoff's "next card" without checking `plans/plan_slice.py <card>`; it was already LANDED.
- Max merged #124 and #125 seconds after `fast` started; say "wait for the green tick" before he clicks.
- New PowerShell windows open in C:\Users\Max: every command given to Max starts with `cd C:\Autotrade;`.
