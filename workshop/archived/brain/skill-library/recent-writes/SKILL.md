---
name: recent-writes
description: List every file written under a root since a time (an ISO time, the last N minutes, or another file's modification time such as the last state packet), skipping caches, venvs and personal-notes paths, grouped by top-level folder and labelled per file by the git repo that holds it - UNTRACKED, MODIFIED, COMMITTED, IGNORED or NO-GIT - with git asked once per repo, read-only. Use this whenever Max or a session asks who touched what, what changed since the last packet or since a peer session started, what a concurrent session wrote while you worked, whether a run left stray files, or is about to sweep modification times by hand. Pairs with tree-status, live-root-pollution-guard and session-roster.
---
# recent-writes

## The problem
74 modification-time sweeps in 10 sessions (unbuilt/UNNAMED_FOUND.md #9: 085faced L332, L21886; 4443f5bc L5788).
Sessions 6317367e (L291/340) and 527c6176 (L411/483) both rebuilt the mtime + git sweep by hand and proposed adding
it to the state packet. tree-status shows only git-dirty files (a file written then committed vanishes from it, and
ignored data is invisible); live-root-pollution-guard's `rootsnap.py` needs a "before" snapshot taken in advance.
The first real run (2026-10-16, C:\Autotrade, last 240 minutes) found 12,791 files: 12,686 IGNORED stock CSVs from
the harvest download, the writer chain MODIFIED, 94 skill files COMMITTED at 06:35Z, and one UNTRACKED file in data.

## Procedure
1. Pick the bound: `--since-file` the last packet / your session's first file, or `--minutes`, or `--since`.
2. Run on the root; use `--hide IGNORED` when a download floods the view.
3. Read per group: UNTRACKED = written and never added (landing candidates or strays); MODIFIED = uncommitted
   edits (whose? compare with writer-pen / session-roster); COMMITTED = written then landed.
4. Never act on another session's files from this list alone - ask through the mailbox.

## Tool
```
python recent_writes.py C:\Autotrade --minutes 240 --max-per-group 4 --hide IGNORED
  recent-writes: 104 files under C:\Autotrade since 2026-10-16 05:11Z
    [shared] 1 files  MODIFIED=1
      10-16 08:48Z  MODIFIED   shared/writer.chain.jsonl
    [.claude] 94 files  COMMITTED=94
python recent_writes.py C:\Autotrade --since-file C:\Autotrade\STATE_PACKET.md --json
python recent_writes.py --selftest        # 10 PASS lines, SELFTEST OK (git labels need git on PATH)
```
Exit 0 files found, 1 none, 2 bad args.

## Proof
Selftest 10/10 (builds a temp repo with tracked, modified, committed, ignored and untracked files). Planted 8,
caught 8 (time bound inverted; no pruning; skip ignored; MODIFIED reported as COMMITTED; ignored dirs not matched;
path not made relative to the repo; root files grouped wrong; missing time bound accepted).

## Provenance
skill-foundry dry run 2026-10-16: `recent-writes: PASSES ALL GATES (dry run - nothing created)` (top finder hit
uncommitted-record-sentinel norm 0.32). [REAL: unbuilt/UNNAMED_FOUND.md #9 - 74 mtime sweeps in 10 sessions]

Pairs with tree-status, live-root-pollution-guard, session-roster, check-under-concurrent-writers.
