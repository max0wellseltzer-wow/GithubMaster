I found no broken links and no tag mismatches. The note has some text that repeats two sibling notes and some claims that conflict with them. I could not check any claim about the plugin itself, because it lives outside this repo.

## Broken links
- H04.md has no wiki links (`[[...]]`) and no markdown links. Every path in it is plain text: CV-relative paths (e.g. H04.md:103) and Windows paths (H04.md:3, :14). So there are no links to break.
- The plugin root `C:/Users/Max/.claude/plugins/cache/caveman/caveman/4.1.0` (H04.md:3) and the script `.../scratchpad/xp/h04_final.py` (H04.md:14) are on another machine, not under `/home/user/GithubMaster`. **NOT CHECKED**.

## Tags
- H04.md has no frontmatter and no `#tags`. The four other notes I read in the folder have none either: H01.md:1, H02.md:1, H03.md:1 and H05.md:1 all start straight with a `#` heading. So the tags match; nothing to fix.
- I could only open files I could name, so I read H01, H02, H03 and H05 (README.md does not exist). Any other notes in the folder, such as H06 and later: **NOT CHECKED**.

## Text that repeats another note
| H04 text | Repeats |
|---|---|
| H04.md:103: the plugin.json hook lines 15/27/39/51 and which script each one runs | **H03.md** §1, lines 9-13 |
| H04.md:106: caveman-stats requires caveman-config at line 27; caveman-parse does at line 46 | **H05.md** §1 table, lines 13-14 |
| H04.md:104 (activate → config at line 148) and H04.md:105 (mode-tracker → config/parse at lines 61 and 103) | partly **H05.md**:10, :12 |
| H04.md:96, the skills row (22 SKILL.md, 75,754 B) and agents 4,719 B (H04.md:34) | **H03.md**:16, :18 |
| H04.md:91: plugins/caveman is "CI-mirrored" | **H03.md**:78 |

Only the first two are pure repeats, so the diff shortens those and points to H03 and H05. H04.md:104-105 also contain things H05 does not have (cavecrew-model-overrides at line 211, the execFileSync spawn), so they stay.

## Claims that do not match
- **H04 and H05 disagree.** H04.md:108 says cavecrew-model-overrides.js writes `agents/cavecrew-*.md` with the write path at lines 118-140, and calls this "a write into a reached folder" (meaning the plugin's own `agents/`). H05.md:16 and :35 give lines 122-146 and the target `<claude>/agents/cavecrew-*.md` (the user's config folder). At least one of the two is wrong. Which one: **NOT CHECKED**.
- H04.md:104 says caveman-activate.js also requires cavecrew-model-overrides (line 211). H05.md:10 lists only `./caveman-config (line 148)` for that file. H05 may just be missing it. **NOT CHECKED**.
- The numbers inside H04 add up. A bytes: 1,998 + 4,719 + 839 + 75,754 + 152,755 = 236,065, which matches H04.md:7 and :19. B: 21,386 + 89,261 + 22,373 = 133,020, which matches :8. The src A bytes (152,755) also equal the sum of the six hook file sizes in H05.md:10-16. Whether any of them still match the plugin on disk: **NOT CHECKED**.

## Diff
```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H04.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H04.md
@@ -100,12 +100,12 @@
 
 ## Reachability chain (automatic tier)
 
-- .claude-plugin/plugin.json:15 runs src/hooks/caveman-activate.js (SessionStart). :27 runs it with --subagent (SubagentStart). :39 runs src/hooks/caveman-mode-tracker.js (UserPromptSubmit). :51 runs src/hooks/caveman-stats.js --record (SessionEnd).
+- Hook wiring (plugin.json:15, 27, 39, 51 → caveman-activate.js, the same with --subagent, caveman-mode-tracker.js, caveman-stats.js --record): see H03 §1.
 - caveman-activate.js requires caveman-config via requireSibling (line 148) and cavecrew-model-overrides (line 211). Hook-side reads of the mode files go through loadRuleset in caveman-config.js:852.
 - caveman-mode-tracker.js requires caveman-config (line 61) and caveman-parse (line 103). It also spawns caveman-stats.js as a child when the prompt matches /caveman-stats (line 206-230, execFileSync with timeout 2500).
-- caveman-stats.js requires caveman-config (line 27). caveman-parse.js requires caveman-config (line 46).
+- caveman-stats.js and caveman-parse.js each require caveman-config: see the H05 §1 table.
 - SKILL_MODES = caveman, ultracave, megacave (caveman-config.js:815). Those three SKILL.md files are read at runtime by loadRuleset.
-- cavecrew-model-overrides.js writes agents/cavecrew-*.md only when an env var CAVECREW_*_MODEL is set (lines 24-26, write path 118-140). Otherwise it does nothing. This is a conditional write into a reached folder.
+- cavecrew-model-overrides.js writes agents/cavecrew-*.md only when an env var CAVECREW_*_MODEL is set (lines 24-26, write path 118-140). Otherwise it does nothing. This is a conditional write into a reached folder. CONFLICT: H05 §2 gives the write lines as 122-146 and the target as `<claude>/agents/cavecrew-*.md` (the user's config folder, not the CV agents/ folder). Not re-checked; resolve against the source.
 - Discovery of skills/, commands/ and agents/ by Claude Code: not on disk here. Labelled CLAIMED by CLAUDE.md:73 and CLAUDE.md:75 ("auto-discovery"). Not verified against Claude Code source.
 
 ## Method note and a correction
@@ -122,6 +122,7 @@
 
 - The commands/*.toml status (Codex/Gemini only) is CLAIMED by CLAUDE.md:75, not confirmed against Claude Code's loader.
 - B's installer/lib/openclaw.js: its own require list was not followed in this pass.
 - .in_use owner: UNKNOWN.
+- H05 §1 lists caveman-activate.js as requiring only caveman-config (line 148). This note also names cavecrew-model-overrides (line 211). One of the two notes needs fixing.
```

The script code at H04.md:133-236 records what was actually run, so I left it unchanged. It has one redundant check at H04.md:180: `startswith("agents/") and startswith("agents/cavecrew-")`.
