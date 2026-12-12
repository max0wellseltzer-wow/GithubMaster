The note has 5 broken links, 2 kinds of tag mismatch, 6 places where it repeats sibling notes, and 6 claims the repo has since overtaken (plus a seventh I couldn't check). FACTS.md is the frozen digest handed to the wave-2 agents (MISSION_STATE.md:115). So the diff fixes links and tags and marks overtaken lines, but leaves the original numbers in place.

## Broken links
| FACTS.md line | Target | Status |
|---|---|---|
| 8 | `loadout/kits/plugins/plugins.lean/install.py` | Missing. Kits now sit in a group folder (README.md:121, :148). The file is at `loadout/kits/limit/plugins/plugins.lean/install.py`, and its lines 10-12 still hold the quoted rule. |
| 2 | `xp/<ID>.md` | No `xp/` folder. Agent reports sit beside FACTS.md (parent note `…cross.md:24`). Checked: `H07.md:1`, `S11.md:1`. The other agent files are NOT CHECKED one by one. |
| 129 | `xp/READINGS.md` | Missing. `READINGS.md` beside FACTS.md exists (:1). |
| 141 | `xp/S11.md` | Missing. `S11.md` exists (:1). |
| 24 | `GATE1` | Exists as `GATE1.txt` (:2 confirms n=1260, median 0.363). |
| 19, 101, 110 | hooklab READMEs; `plugin/config.py`; `docs/HONEST-NUMBERS.md` | Outside this repo (C:/ paths, other projects). NOT CHECKED. |

## Tags
- The sibling notes (CROSS_BENCH_MISSION_2_DRAFT.md:26-27) use only `[me]`, `[agent <ID>]` and `[own]`, and grade weak evidence separately (S2/S3, :65). FACTS.md puts `weak` inside the tag at :25 and :75.
- FACTS.md:141 has a bare `[agent]`. Everywhere else an agent tag names the agent (here S11).
- Lines 77-80 and 94-96 have no tag. NOT CHECKED which source they came from, so the diff does not invent one.
- FACTS.md:1-3 are three `#` headings. Every sibling has one H1 title followed by prose (MISSION_STATE.md:1, `…cross.md:1`).

## Text that repeats another note (kept, because it is what the agents read)
- **Max's words (:6-7):** same as MISSION_STATE.md:3-4 and the parent note `2026-11-17_2136_…-cross.md:64-65`.
- **Max's rule (:8-10):** same as MISSION_STATE.md:57-60, CROSS_BENCH_MISSION_2_DRAFT.md:56-58 and the parent note :44-46.
- **Hook text sizes (:20-22) and context shares (:15-17):** close to word for word with MISSION_STATE.md:110-114.
- **"NO piece for" (:108-109):** same as MISSION_STATE.md:94-95.
- **hooklab summary (:110-114):** same as MISSION_STATE.md:62-79.
- **Deny list, te-spawn files, TE evidence (:40-49, :55-57):** same as CROSS_BENCH_MISSION_2_DRAFT.md:129-148.

## Claims that no longer match
- **:8 path:** the file moved (see the links table).
- **:156 piece path:** a kit is now `loadout/kits/<group>/<thing>/…` (README.md:121, :139).
- **:106 map size:** "8,022 bytes, capped" is out of date. The cap is now 16,000 (graph_map.py:45, :17), and every telling name fits in 10,645 B (:46).
- **:107 plugins.lean:** no longer a fixed list. Three web plugins are the default (install.py:23), and `--off` names any others (:33).
- **:108-109 "NO piece for":** the repo now has a caveman kit (README.md:146), the `tools`/`skills` kits (:148), a stack that stops "a session going round in a circle" (:55), top5's "unused tool schemas denied" (:66), and `ghm usage` (:25).
- **:35, :40-45, :49:** the parent note says these were closed on 2026-11-18. The deny entries were given back and a protect list was set (:111). The leak was fixed locally and reported (:113-114).
- **:159 (layout guard refuses new .md outside templates and skeletons):** VAULT.md:36 says new pages are allowed under `workshop/vaults/`. I did not read the guard: NOT CHECKED.

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/FACTS.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross/FACTS.md
@@ -1,9 +1,14 @@
-# FACTS for wave 2 (2026-11-17). Tags: [me] checked by the lead session itself; [agent] reported by a
-# wave-1 agent, file xp/<ID>.md, not re-checked; [own] the tool's own claim about itself. Bytes are bytes,
-# not tokens, unless a line says tokens.
+# FACTS for wave 2 (2026-11-17)
+
+Tags: [me] checked by the lead session itself; [agent <ID>] reported by a wave-1 agent, file <ID>.md
+beside this one, not re-checked; [own] the tool's own claim about itself. Bytes are bytes, not tokens,
+unless a line says tokens. This is the digest as the wave-2 agents read it. Lines marked "Later:" were
+added afterwards. What was closed on 2026-11-18 is in `../2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md`,
+section "Closed, 2026-11-18".
 
 ## The job, in Max's words
 "your cross pollinating the redundant tokeneconomizer and caveman to produce something leaner and more
 efficient at its job then both." Megacave joins as a third subject, and his own protocols as further subjects.
-Max's standing rule, as worded in loadout/kits/plugins/plugins.lean/install.py:10-12 [me]: "a plugin stays on
+Max's standing rule, as worded in loadout/kits/limit/plugins/plugins.lean/install.py:10-12 [me]: "a plugin stays on
 unless it gets in the way of a GithubMaster piece, and what it costs in tokens is never by itself a reason to
@@ -22,6 +27,6 @@
   934 hook runs; caveman about 1 KB over 74 runs [agent S09].
 - Output text costs a median 0.363 tokens per character (0.362 per UTF-8 byte, i.e. 2.76 bytes per token),
-  n=1,260 text-only messages [me, GATE1]. A CJK character costs about 1.64 tokens against 0.384 for other
-  characters on claude-fable-5-2, from only 3 messages [me, GATE1, weak].
+  n=1,260 text-only messages [me, GATE1.txt]. A CJK character costs about 1.64 tokens against 0.384 for other
+  characters on claude-fable-5-2, from only 3 messages, so a weak figure [me, GATE1.txt].
 - 15 plugins enabled for GithubMaster show the model 71 skill/agent entries, 15,884 description bytes;
@@ -35,5 +40,6 @@
   sessions; written after 60 quiet minutes; toolprune_protect=[] is the user's never-prune list);
   loopguard="nudge"; microskills="off" (max 4 facts, 150 tokens); repomap="off" (2,048 tokens).
+  Later: one global protect list was set on 2026-11-18 (see the note named at the top).
 - T1 toolprune: a tool in the catalog and never called for 2+ sessions and 10+ prompts (or 5+ sessions) is
@@ -44,8 +50,10 @@
   the 101 entries: record and file disagree [me]. Tools here are deferred, so a denied tool saves its name
   from a list, not a schema.
+  Later: the 738 deny entries were given back on 2026-11-18 (see the note named at the top).
 - T2 loopguard: learns an "envelope" of normal tool calls per turn; a judge (haiku via `claude -p`, 180 s
   timeout) decides, a writer redirects. 2 nudges ever, both in one Autotrade.3 session; 3 judge timeouts;
   a successful judge call costs about 9.4k-10.2k effective tokens [agent S02, H02]. On Windows its spawn
   fallback wrote the full environment to te-spawn-*.json and left 23 files behind [me; deleted on Max's word].
+  Later: fixed in the local copy and reported to Microsoft as VULN-269242 (see the note named at the top).
 - T3 microskills (repo facts injected at start): off; 0 facts injected in 174 session records [agent H02];
@@ -72,7 +80,7 @@
   same file in characters: caveman -6.6%, ultracave -40.6%, megacave -63.1% chars but -38.8% bytes;
   "Answer concisely." alone is -37.0% versus no instruction [agent S13]. With GATE1's rates megacave is
-  about -32% tokens and ultracave about -41% versus that control [me, weak]. The user's outputStyle is
+  about -32% tokens and ultracave about -41% versus that control, a weak estimate [me]. The user's outputStyle is
   already "Concise" [agent H09].
@@ -103,11 +111,16 @@
   bash compression (7 runs; 554 skipped for exceeding a 0.625 s hook budget), a code map, a per-prompt
   context line, checkpoints [agent S07, H08].
 - graphify.base+map: 8,022 bytes at every session start, capped [me].
-- plugins.lean: switches a fixed list of 3 web plugins off for a repo; no usage detection [agent S12].
+  Later: the cap is 16,000 bytes since 2026-11-19 (loadout/kits/find/graphify/graphify.base+map/graph_map.py:45).
+- plugins.lean: switches 3 web plugins off for a repo by default, or the ones named with --off; no usage
+  detection [agent S12; loadout/kits/limit/plugins/plugins.lean/install.py:23,33].
 - GithubMaster has NO piece for: terse reply style, tool-list pruning, loop detection, measuring whether a
   piece is used, automatically learned facts, per-skill trimming [agent S12].
+  Later: the repo now has a caveman kit (kits/shrink), tools and skills kits (kits/limit), a stack that stops
+  a session going round in a circle, top5's unused-tool deny and `ghm usage` (README.md:25,55,66,146,148).
 - hooklab (Max's lab, nothing wired) [me, READMEs]: L2 read-once DEAD (0 repeat reads); L3 "triangle" prints
@@ -126,7 +139,7 @@
   answered; a cross that yields nothing stays in the table.
 
-## Science read (xp/READINGS.md)
+## Science read (READINGS.md)
 - R1 meaning sits in a space partly shared across languages; visible prose is not the computation.
@@ -138,7 +151,7 @@
 - R6 a whole grammar book in context gets a model part of the way to a new language, below a human learner.
 
-## What Claude Code does natively (added after batch W2a started; from xp/S11.md, official docs, [agent])
+## What Claude Code does natively (added after batch W2a started; from S11.md, official docs, [agent S11])
 - Terse style: output styles are native; a custom style is one Markdown file in <project>/.claude/output-styles,
@@ -153,6 +166,7 @@
 
 ## Constraints on any child
-- GithubMaster pieces live at loadout/<kind>/<thing>/<thing>.<variant>/ with install.py; standard library
+- GithubMaster pieces live at loadout/<kind>/<thing>/<thing>.<variant>/ (a kit one level deeper, at
+  loadout/kits/<group>/<thing>/<thing>.<variant>/) with install.py; standard library
   only; the docstring is the documentation; a variant holds only what differs; nothing may exist twice; a
```

The line numbers in the hunk headers are approximate. Apply it by matching the text, not the offsets.

The same old path `loadout/kits/plugins/plugins.lean/install.py` also appears in three sibling notes: MISSION_STATE.md:57, CROSS_BENCH_MISSION_2_DRAFT.md:56, and the parent note at :44. The diff above does not touch them.
