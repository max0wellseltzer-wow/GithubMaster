---
name: scratch-clean
description: "Delete files and folders the session itself made - scratch clones, temp outputs, __pycache__, .bak files - with one scoped command instead of rm -rf / rm -f / Remove-Item -Recurse that the guard blocks: only strictly inside a scratch root that is itself inside the temp folder (or $CLAUDE_JOB_DIR), never the root, never through a symlink or junction (the link is unlinked, its target never entered), read-only git objects included, with a dry run. Use this whenever you are about to remove a scratch clone before re-cloning, clean temp outputs or __pycache__, after tv-guard blocked an rm -rf or rm -f, after Remove-Item on system path '/' is blocked, before writing a one-off delete script, or someone says clean up the scratchpad, delete that clone or remove the temp files."
---
# scratch-clean

## The problem
Layer 9 of the 2026-10-16 mining collected every denial in all 138 transcripts: 17 of the 85 distinct denials were
tv-guard blocking `rm -rf` / `rm -f`, mostly inside scratchpads - 085faced 10-13T09:04 twice ("rm -rf land_clone &&
git clone"), f562dc10 10-11T21:26 ("rm -rf name-col; git clone"), 085faced/agent-a983823f 10-15T19:26 (a skill's
__pycache__), 4443f5bc 10-15T18:02 (`rm -f ../resolve_blend.py.bak`); 6 of the 17 were subagents. Each block cost a
retry and often a renamed clone folder that was never cleaned (the scratchpads hold 18,781 .py files, mostly in
abandoned clones) on a 4 GB, small-disk PC. guard-respect already names the honest route - "a small script that
unlinks only the named files it created" - and this is that script, written once.

## Procedure
1. Name the root: the session's scratchpad (or the job's tmp folder). It must sit inside the system temp folder or
   $CLAUDE_JOB_DIR, and it is never deleted itself.
2. `--dry-run` first when the path is a folder you did not just make; read the counts.
3. Run it for real; read each line. REFUSED is the answer, not an obstacle: do not retry it another way
   (guard-respect). A path outside the root is Max's to delete - give him the one-line command.
4. Re-clone into the same folder name afterwards; no clone_2, clone_3 trail.

## Usage
```
python scratch_clean.py --root <scratchpad> land_clone __pycache__ ../resolve_blend.py.bak [--dry-run]
removed rank_stats.py: 1 files, 0 dirs, 0 links (targets untouched)
removed __pycache__: 2 files, 1 dirs, 0 links (targets untouched)
REFUSED C:/Autotrade/README.md: not strictly inside a scratch root
python scratch_clean.py --selftest      # 13 PASS lines (temp dirs; real junctions on Windows)
```
Exit 0 nothing refused, 1 something refused, 2 bad arguments. Relative paths are from the current folder.

## Making the guard allow it (Max's choice, not done)
tv-guard could allow `python <skills>/scratch-clean/scratch_clean.py` by name as the scoped delete; that is a
one-line allowlist change in the guard, which is Max's to make. Until then the tool is allowed because it is a
python command, and the guard's rm rule stays exactly as it is.

## Evidence
Real run 2026-10-16 in this build's own folder: three leftover files and a __pycache__ removed; a path in the repo
refused. Planted 7, caught 5 on the first selftest: computing the root check on the unresolved parent survived (a
link that lives outside, reached through a junction, would have been deleted) and so did dropping abspath; two cases
added (that link; `root/x/..`, the root in disguise) and the rerun caught 6 of 7. The survivor (dropping abspath) is
redundant with the realpath check, which refuses `root/x/..` on its own.

## Scars
- 2026-10-23 (session cd78402b, L9208-L9234): freeing disk after a speed test, `rm -rf` on the 6.4 GB scratch copy of
  the real cache was blocked (L9208); the PowerShell route `Get-ChildItem $p -File | Remove-Item -Confirm:$false` was
  blocked too, with "Remove-Item on system path '/' is blocked" (L9220, again L9228) although the path was inside the
  scratchpad. Then a one-off `drop_real_copy.py` was written by hand (L9234: assert "scratchpad" in the path, unlink
  files). This tool already did that job: `python scratch_clean.py --root <scratchpad> speed/real/cache --dry-run`,
  then without `--dry-run`. Do not try PowerShell after a blocked rm (it is the same action, guard-respect), and do
  not write a new delete script; use this one.

Pairs with guard-respect (why rm is blocked; never route around it), windows-gotchas (read-only git objects,
Git Bash paths given to PowerShell), long-job, subagent-preamble (tells subagents to use this, not rm -rf).
