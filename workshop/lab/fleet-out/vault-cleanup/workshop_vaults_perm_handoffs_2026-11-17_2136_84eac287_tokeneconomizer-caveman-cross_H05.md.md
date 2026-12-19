# H05.md tidy-up: two cross-note conflicts, one repeated hook-wiring note, no broken links or tag problems

None of the folder's notes have links or tags. I found two places where H05 disagrees with H04, and one sentence that repeats H03 and H04. Most of H05's claims are about files on another machine (`C:/Users/Max/...`), so I couldn't check them from here.

## Broken links
- None. H05 has no wikilinks or markdown links (`H05.md:1-108`). The one path that would count as a link target is the plugin root at `H05.md:3`. It points to `C:/Users/Max/...` on a Windows machine, and the same plugin path under `/home/user/.claude` doesn't exist. Its target is **NOT CHECKED**.

## Tags
- None to fix. H05 has no tags. Neither do H01, H02, H03, H04 or H06 (I read each in full), so there's no folder convention it breaks.
- A different difference: H01, H03, H04 and H06 all end with a harness model-ID line (`H01.md:61`, `H03.md:83-84`, `H04.md:127-129`, `H06.md:89-91`). H05 doesn't have one. I can't tell which model wrote H05, so I didn't add one.

## Text that repeats another note
- `H05.md:18` ("stats hook … registered as SessionEnd with `--record` in .claude-plugin/plugin.json:46-51") repeats **H03** (`H03.md:12`) and **H04** (`H04.md:103`). The line range also disagrees with H03, which puts the SessionEnd block at `:46-57`. The command line is `:51` (`H03.md:13`, `H04.md:103`).
- The "requires" column at `H05.md:10,12-14` repeats **H04**'s reachability chain (`H04.md:104-106`): line 148, lines 61/103, line 27 and line 46. I kept the table because it also lists bytes and modules, but I fixed the parts that conflict (next section).
- `H05.md:108` repeats the same hook wiring a third time.

## Claims that conflict or are unverified
- **`H05.md:10` conflicts with H04.** H05 says caveman-activate.js requires only `./caveman-config` (line 148). H04 says it also requires `cavecrew-model-overrides` (line 211) (`H04.md:104`). Against the source: NOT CHECKED.
- **`H05.md:16` conflicts with H04.** H05 puts the rewrite of `agents/cavecrew-*.md` at lines 122-146. H04 says "write path 118-140" (`H04.md:108`). Against the source: NOT CHECKED.
- **`H05.md:48` holds in this checkout.** It says there's no repo config at the GithubMaster root. Neither `/home/user/GithubMaster/.caveman.json` nor `/home/user/GithubMaster/.caveman/config.json` exists. That fits the claim, though this checkout may not be the worktree the note meant.
- **Everything else is NOT CHECKED.** That covers every `caveman-*.js:NNN` citation, the byte counts, the env values and the data-file numbers (`H05.md:8-108`). They all point at `C:/Users/Max/...`, which isn't readable here.

## Diff

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H05.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/H05.md
@@ -7,12 +7,12 @@
 
 | File | Bytes | Requires / role |
 |---|---|---|
-| caveman-activate.js | 32019 | fs, path, os; requires ./caveman-config (line 148) |
+| caveman-activate.js | 32019 | fs, path, os; requires ./caveman-config (line 148); H04 also cites cavecrew-model-overrides (line 211), recheck |
 | caveman-config.js | 40050 | fs, path, os; the shared config and flag module |
 | caveman-mode-tracker.js | 24368 | fs, path, os, child_process; requires caveman-config and caveman-parse (lines 61, 103) |
 | caveman-parse.js | 18199 | requires ./caveman-config (line 46) |
 | caveman-stats.js | 31264 | fs, path, os; requires ./caveman-config (line 27) |
 | caveman-host-session-start.js | 3551 | reads skills/<mode>/SKILL.md (line 43) |
-| cavecrew-model-overrides.js | 6855 | fs, path; rewrites agents/cavecrew-*.md (lines 122-146) |
+| cavecrew-model-overrides.js | 6855 | fs, path; rewrites agents/cavecrew-*.md (lines 122-146; H04 cites 118-140, recheck) |
 
-Note: the stats hook (caveman-stats.js) is registered as SessionEnd with `--record` in .claude-plugin/plugin.json:46-51.
+Hook wiring (event to script, incl. SessionEnd `caveman-stats.js --record`) is in H03 §1 and H04 "Reachability chain"; not repeated here.
 
 ## 2. Paths read or written (flag, stats, config)
 
@@ -105,4 +105,4 @@
 ## 6. Sources
 - Code: caveman-stats.js, caveman-config.js, caveman-activate.js, caveman-mode-tracker.js, caveman-parse.js, cavecrew-model-overrides.js (in src/hooks/).
 - Data: `C:/Users/Max/.claude/.caveman-history.jsonl`, `.caveman-mode-log.jsonl`, `.caveman-sessions/*.mode`.
-- Hook wiring: .claude-plugin/plugin.json:46-51.
+- Hook wiring: see H03 §1 (SessionEnd block plugin.json:46-57, command at :51).
```

The diff doesn't pick a winner in the two H05/H04 conflicts (lines 211 and 118-140 vs 122-146). It marks both for rechecking, because neither note can be checked against `caveman-activate.js` or `cavecrew-model-overrides.js` from this machine.
