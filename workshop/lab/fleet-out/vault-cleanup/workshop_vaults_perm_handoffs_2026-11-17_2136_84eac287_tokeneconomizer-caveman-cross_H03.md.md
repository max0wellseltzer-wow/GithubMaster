No links or tags needed fixing. The changes are a handful of cross-references and wording fixes. None of the note's facts about the plugin could be checked against this repo.

## Links
- The note has no markdown links or wikilinks. It only names other notes in plain text: H09 (line 77) and S04/S06 (line 81). All three exist in the same folder; I read `H09.md`, `S04.md` and `S06.md`.
- The Windows paths (plugin root `C:/Users/Max/.claude/plugins/cache/caveman/caveman/4.1.0` and the `scratchpad/h03_*.py` scripts, lines 3-4) are outside this repo. **NOT CHECKED.**

## Tags
- H03 has no tags and no frontmatter. Neither do the notes I read in the same folder (H01, H02, H04, H05, H06, H09, S04, and the first 30 lines of S06), so nothing is out of step. I did not list the folder, so any other notes in it are **NOT CHECKED**.

## Repeated text
- **Hook list (H03:8-13)** repeats H04:103, which gives the same four hooks at plugin.json:15/27/39/51. H05:18 repeats the SessionEnd line. I kept H03's list because it adds timeouts and the `command -v node` guard, and added a pointer to H04.
- **H03:78** ("CLAUDE.md:99 calls plugins/caveman 'Claude Code plugin distribution (CI-mirrored)'") is almost word for word H04:91. I replaced it with a pointer.
- **Per-skill file bytes (H03:22-43)** match S04:26-47 exactly (e.g. caveman 4678, caveman-learn 11515). The description bytes differ (caveman 203 vs S04's 211; cavecrew 234 vs 242). That is a method difference, not an error: H03:4 joins folded lines with spaces, and S04:4 keeps newlines and indent ("slight overestimates"). I added a note so readers don't take it for a conflict.

## Claims checked against other notes
- **H03:77** passes the "other install" question to H09, while S04:78 passes the plugins/caveman question back to H03. H09:51-53 answers it: installed_plugins.json lists one caveman install, 4.1.0 at this root.
- **H03:56** says it is UNKNOWN whether Claude Code reads `.toml`. H04:78 cites CLAUDE.md:75 saying the seven `.toml` files are Codex/Gemini stubs, and H04:123 marks that as CLAIMED. I added the pointer and kept the uncertainty.
- **H03:81** says no savings claim was read. S04:68-75 and S06:17+ list them, so I added pointers.
- **H03:61** puts ultracave and megacave in group (a) with an "excluded" tag, which makes the list hard to read. I moved them to their own line.
- **Arithmetic:** I re-added every total in §2-§3 (4,010; 75,754; 3,942; 595; 4,719; 812; 3,631; 825; 1,245; 1,561; 4,443) and all match the table.
- **Against the plugin files themselves** (plugin.json lines, hashes, CLAUDE.md:195/418/99, installer/install.js:1304-1305, 1588): **NOT CHECKED.** Those files are in the Windows plugin cache, not in this repo.

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H03.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H03.md
@@ -6,12 +6,13 @@
 ## 1. Manifest and hooks
 - plugin.json (.claude-plugin/plugin.json:1-59): no `skills`, `commands`, `agents` or `mcpServers` key. Claude Code therefore uses the default folders at the plugin root (skills/, commands/, agents/).
-- Hooks (plugin.json lines in brackets):
+- Hooks (plugin.json lines in brackets; the require chain behind each script is in H04 "Reachability chain"):
   - SessionStart [:10-21], timeout 30: `node "$HOOK_ROOT/src/hooks/caveman-activate.js"`
   - SubagentStart [:22-33], timeout 30: same script with `--subagent`
   - UserPromptSubmit [:34-45], timeout 30: `src/hooks/caveman-mode-tracker.js`
   - SessionEnd [:46-57], timeout 5: `src/hooks/caveman-stats.js --record`
   - Every command starts with `command -v node >/dev/null 2>&1 || exit 0` and rewrites a leading `/x/` in CLAUDE_PLUGIN_ROOT to `x:/` with sed (line 15, 27, 39, 51).
 
 ## 2. Inventory (script output)
 Skills (skills/**/SKILL.md): 22 files, file bytes 75,754. Description bytes, all 22: 4,010.
+Description bytes differ from S04's table (e.g. caveman 203 here, 211 in S04) because S04 keeps newlines/indent of folded descriptions (S04:4); file bytes agree.
 Commands (commands/): 8 files, 1 .md (caveman-init.md, 839 bytes, description 84) and 7 .toml; file bytes 3,942; description bytes 595 (all 8).
@@ -55,11 +56,12 @@
 
-Note: caveman-init has a .md and a .toml; the .toml files may be a second format. Whether Claude Code reads .toml is UNKNOWN from disk (nothing in plugin.json names it).
+Note: caveman-init has a .md and a .toml. Nothing in plugin.json names the .toml files. H04 cites CLAUDE.md:75 calling them Codex/Gemini stubs; that is CLAIMED, not checked against Claude Code's loader (H04 open items).
 
 ## 3. Model-visible descriptions (skills with disable-model-invocation not true)
 Visible skills: 20, description bytes 3,631. Two skills (megacave 192, ultracave 187; 379 bytes together) are hidden from the model.
 Split (script grouping; the grouping is my classification, see note):
-- (a) terse-output modes and formats: caveman, ultracave excluded (hidden), megacave excluded (hidden), caveman-commit, caveman-review, caveman-help, cavecrew. 5 skills, 825 bytes.
+- (a) terse-output modes and formats: caveman, caveman-commit, caveman-review, caveman-help, cavecrew. 5 skills, 825 bytes.
+  (ultracave and megacave belong here too but are hidden, so they are not counted.)
 - (b) coding-workflow: caveman-explore, investigate-first, lean-build, migration, safe-refactor, surgical-patch, verify-and-stop. 7 skills, 1,245 bytes.
@@ -76,9 +78,9 @@
 Five of six match. CLAUDE.md:195 says caveman-stats copy is hand-committed and the sync does not touch it. CLAUDE.md:418 says never edit the synced copies.
-Loading: plugin.json has no key pointing at plugins/caveman/. A search of all .json/.md/.toml/.js in the root found plugins/caveman mentioned only in CLAUDE.md, INSTALL.md, installer/install.js:1304-1305, 1588, and src/plugins/opencode/ docs. Inference: this 4.1.0 root loads only the top-level skills/. The plugins/caveman copy is a separate distribution, not loaded from this root. Whether a different install loads it is for H09.
-Note: CLAUDE.md:99 calls plugins/caveman "Claude Code plugin distribution (CI-mirrored)".
+Loading: plugin.json has no key pointing at plugins/caveman/. A search of all .json/.md/.toml/.js in the root found plugins/caveman mentioned only in CLAUDE.md, INSTALL.md, installer/install.js:1304-1305, 1588, and src/plugins/opencode/ docs. Inference: this 4.1.0 root loads only the top-level skills/. The plugins/caveman copy is a separate distribution, not loaded from this root (see H04's plugins row for its role). H09 §6 found one caveman install only (installed_plugins.json: 4.1.0 at this root), so no other install that could load the copy was found.
 
 ## 5. Stated savings in the manifests
-Not measured here (S04/S06 cover claims). No quantitative savings claim was read in this task.
+Not measured here. No quantitative savings claim was read in this task; the skills' own claims are listed in S04 "Own statements about token savings" and triaged in S06 "Claims".
```
