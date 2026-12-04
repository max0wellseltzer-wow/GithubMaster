I found no broken links and no tag problems. I changed three things: the method line contradicted the note's own later lines, two facts repeat S02, and the open "Engine location is for S02" question is now answered by S02.

The plugin files themselves are on `C:/Users/Max/...`, outside this repo, so I could not compare the file table, byte sizes, hashes or line citations with the disk. **NOT CHECKED.** All I could check was that the table adds up and matches the other notes in the folder.

### Links
- The note has no markdown or wiki links. Its only cross-reference is the plain-text "S02" at `H01.md:59`, and `S02.md` exists (`S02.md:1`).

### Tags
- H01 has no tags or frontmatter. Neither do the siblings I read: `H02.md:1`, `H03.md:1`, `S01.md:1` and `S02.md:1` all start straight with a `#` heading. So there is no mismatch. (`README.md` does not exist in the folder.)

### Text that repeats another note
- **Hook timeouts** (`H01.md:60`) repeat **S02** almost word for word. S02 also gives line numbers ("SessionStart timeout 15 s (line 10), UserPromptSubmit 20 (:21), PostToolUse 60 …", `S02.md:17`).
- **The lib stub resolving to a folder that does not exist** (`H01.md:59`) repeats **S02** (`S02.md:12`).

### Claims that no longer match
- **The method line contradicts the note.** `H01.md:4` says "no hook or script was run", but the note also cites "Totals (script output)" (`H01.md:43`), "checked by script" (`H01.md:59`) and a `diff -u` run (`H01.md:54`). It should say that nothing from the plugin was run and that the author's own read-only scripts were, as S02 does (`S02.md:4`).
- **The open engine question is answered.** `H01.md:59` leaves engine location "for S02". S02 found that the engine loads at run time from TE_REPO, located through `known_marketplaces.json`, and not from the cache (`S02.md:12`, `S02.md:134`).
- **The file count and version agree with S02.** S02 found 32 files in the cache, identical to TE_REPO/plugin (`S02.md:11`, `S02.md:101`), which matches `H01.md:4` and `H01.md:48`. It also confirms version 0.1.0 at `CACHE/.claude-plugin/plugin.json:4` (`S02.md:11`).
- **The totals add up.** The 13 loaded rows sum to 19,226 bytes and the 18 other-host rows to 61,854. Adding README's 59,957 gives 141,037 bytes over 32 files, which matches `H01.md:45-48`.

### Diff
```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H01.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H01.md
@@ -1,6 +1,6 @@
 # H01 TE file map
 
 Plugin root: C:/Users/Max/.claude/plugins/cache/tokeneconomizer/tokeneconomizer/0.1.0
-Method: os.walk over the plugin root (32 files, 141,037 bytes), sizes from os.path.getsize. Read-only; no hook or script was run.
+Method: os.walk over the plugin root (32 files, 141,037 bytes), sizes from os.path.getsize. Read-only; nothing from the plugin was executed (no hook, no plugin script). Counts, existence checks, the diff and the hashes below come from my own read-only script and commands.
 
 ## File table (bytes, role, loaded by Claude Code or not)
 
@@ -56,6 +56,6 @@
 
 ## Other notes
 
-- lib/tokeneconomizer resolves to C:\Users\Max\.claude\plugins\cache\tokeneconomizer\tokeneconomizer\tokeneconomizer, which does not exist (checked by script). The engine package is therefore not inside this plugin folder. Engine location is for S02.
-- Hook timeouts in hooks/hooks.json: SessionStart 15, UserPromptSubmit 20, PostToolUse 60, PostToolUseFailure 60, Stop 10, SessionEnd 10.
+- lib/tokeneconomizer points to a folder that does not exist, so the engine package is not inside this plugin folder. Where the engine actually loads from (TE_REPO, found through known_marketplaces.json): see S02 §1.
+- Hook timeouts in hooks/hooks.json: see S02 §2.
 - Model ID reported by my harness: claude-haiku-5-5 (per system environment text).
```

I left the model-ID line as it is. It is unverifiable, but S02 ends with the same kind of line (`S02.md:140`).
