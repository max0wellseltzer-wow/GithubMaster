# VAULT.md review: workshop/vaults/demo/VAULT.md

## Broken links
- The note has no real links. The only link-shaped text is the placeholder `` `[text](../folder/note.md)` `` at VAULT.md:8, which is an example inside a code span.
- These paths it names do exist: `templates/` (I read templates/finding.md, decision.md, prereg.md and README.md), `notes/` (it is a directory), `.obsidian/` (.obsidian/app.json), `dash/Waiting on Max.base`, `dash/Memory.base` and `dash/Recent.base`. The dashboards are `.base` files, and `dash/Waiting on Max.md` does not exist. The note uses bare names, so that is fine.
- `.claude/hooks/memory.py` (VAULT.md:14) exists at the repo root. There is no copy at `workshop/vaults/demo/.claude/hooks/memory.py`.

## Tags and header
- VAULT.md has no frontmatter and no tags. The templates use `type / status / date` in that order (templates/finding.md:2-4, decision.md:2-4, prereg.md:2-4; templates/README.md:1 says "type, status, date"). VAULT.md:7 lists them as "type, date, status". The diff fixes the order.
- I did not give VAULT.md a `type:` header. dash/Memory.base:3 shows every note that has `type`, so the vault guide would start appearing in the Memory dashboard.
- I could not list the vault root, so I don't know what other notes share VAULT.md's folder or what tags they use. NOT CHECKED.

## Text that repeats another note
The repeated text is in **workshop/vaults/demo/templates/README.md**:
- VAULT.md:7 (every note starts with a header block so Obsidian can list it) repeats templates/README.md:1.
- VAULT.md:8 (link with relative markdown links, `[text](../folder/note.md)`) repeats templates/README.md:12.
- VAULT.md:11 (findings, decisions and preregistrations carry `generated/verified/sources/stale_after`, leave a field empty rather than guess, your own report is not a verification) repeats templates/README.md:3-8.
- VAULT.md:14 (they fill in `answer:` and the next session is shown it at start) repeats the docstring at .claude/hooks/memory.py:6-8.

## Claims that no longer match the repo
1. **VAULT.md:14, the `memory.py add working … --ask` command.** `add` refuses any type not listed in `config/memory-types.txt` (memory.py:39, 45-49, 83-86). That file does not exist at the repo root, and memory.py's ROOT is the repo root because `.claude/` is there (memory.py:37). So `types()` returns `{}` and the command fails with REFUSED. There is no `config/memory-types.txt` inside the vault either.
2. **VAULT.md:14, "the next session is shown it at start".** That only happens through `memory.py --start` (memory.py:160-168, 257). The SessionStart hooks in .claude/settings.json:262-336 never call memory.py, and the PreToolUse hooks (settings.json:169-225) don't call its guard either.
3. **VAULT.md:14, that the question shows up in this vault's dashboard.** memory.py writes notes under `ROOT/<folder>` (memory.py:91-95). That is the repo, not `workshop/vaults/demo/`, so the note would land outside the vault that dash/Waiting on Max.base looks at. Which folder it would use is NOT CHECKED, because the types file is missing.
- These parts still hold: `waiting_on: max` matches `GHM_OWNER: "Max"` (settings.json:385) together with `OWNER.lower()` (memory.py:109) and the filter at dash/Waiting on Max.base:3. The Memory dashboard description matches dash/Memory.base:5-34, the Recent description matches dash/Recent.base:3-4, and `notes/` with relative markdown links matches .obsidian/app.json:2-6.

## Fixes

```diff
--- a/workshop/vaults/demo/VAULT.md
+++ b/workshop/vaults/demo/VAULT.md
@@ -1,16 +1,15 @@
 # What this vault is for
 
 A small demo vault: open it in Obsidian to see the dashboards draw.
 
 How a session uses it:
 - A new note goes in `notes/`, started from a template in `templates/`.
-- Every note starts with a header block (type, date, status), so Obsidian can list and filter it.
-- Link notes with relative markdown links, `[text](../folder/note.md)`: links are what Max's graph view shows.
+- Every note starts with a header block (type, status, date). The header fields, the provenance fields
+  (`generated`, `verified`, `sources`, `stale_after`) and the linking rule are in [templates/README.md](templates/README.md).
 - `.obsidian/` is Obsidian's and Max's. A session does not edit it.
 
-- Findings, decisions and preregistrations carry `generated`, `verified`, `sources` and `stale_after`. Leave a field empty rather than guess. Your own report of your work is not a `verified` entry.
-
 Dashboards in `dash/` (live tables Max reads in Obsidian; a session never edits them):
-- `Waiting on Max`: every note with `waiting_on: max`. A question only Max can answer goes there: `python .claude/hooks/memory.py add working "<title>" --ask "<question>"`. They fill in `answer:`; the next session is shown it at start. Until then, do not decide it yourself.
+- `Waiting on Max`: every note in this vault with `waiting_on: max`. To ask Max something only he can answer, add a note in `notes/` whose header has `waiting_on: max`, `question:` and an empty `answer:`. Max fills in `answer:`. Until he does, do not decide it yourself.
+  (`.claude/hooks/memory.py add … --ask` can't do this yet: `config/memory-types.txt` is missing, it writes outside this vault, and no SessionStart hook runs it.)
 - `Memory`: the memory notes by type, the ones past their `stale_after` date, the ones nobody verified.
 - `Recent`: every note changed in the last week.
```

The relative link `templates/README.md` in the diff points to a file that exists.
