I made three fixes, shown as a diff at the end: one moved path, one stale path, and one paragraph about which stacks carry which goals that is now wrong. The tags are fine and need no change.

## Broken links

Folder files that exist (opened each one):
- The sibling folder files: `CROSS_BENCH_MISSION_2_DRAFT.md`, `MISSION_STATE.md`, `FACTS.md`, `SHORTLIST.md`, `READINGS.md`, `GATE1.txt`, `BRIEFS.md`, `W2.md`, `REF.md`, `H12.md`, `S16.md`, `O02.md`, `X6.md`, `K2.md`, `D3.md`, `NUM.md`, `RB.md`.

Repo paths that exist:
- `README.md`, `workshop/bench/STACKS.md`, `loadout/practices/README.md`, `config/checks.txt`, `loadout/renameGHM.py`.
- `loadout/stacks/*.txt`, `workshop/maps/PIECES.md`, `loadout/guards/rules/rules.base/install.py`.

The folder's other files were NOT CHECKED one by one: `H01`–`H11`, `S01`–`S15`, `O01`, `X1`–`X5`, `K1`, `D1`, `D2`.

Two paths are broken because the kits moved into group folders:
- **Line 44:** `loadout/kits/plugins/plugins.lean/install.py` does not exist. The file is now at `loadout/kits/limit/plugins/plugins.lean/install.py`, and lines 10-12 there still hold the quoted rule (`loadout/kits/limit/plugins/plugins.lean/install.py:10-12`).
- **Line 170:** `loadout/kits/graphify/graphify.base+map/graph_map.py` does not exist. The file is now at `loadout/kits/find/graphify/graphify.base+map/graph_map.py`.

NOT CHECKED (Windows-only paths on Max's PC):
- `C:\brain\brain\handoffs\…`, `C:\SLOPprotocols\…` and `C:\SLOPGITREPOS_…`.
- A copy of the note under `workshop/archived/brain/`. It is in neither `workshop/archived/brain/handoffs/` nor `workshop/archived/brain/brain/handoffs/`.

## Tags

There is nothing to fix. The note has no tags or frontmatter, and neither do the other notes I opened in this folder (`2026-11-16_1358…:1`, `2026-11-23_2132…:1`, `2026-11-30_1000…:1`). The only frontmatter I found is on a note `cache.handoff` wrote (`2026-11-24_0959_30078c92_handoff.md:1-8`), and `VAULT.md:9-10` describes those notes as a separate kind.

## Text that repeats another note

- **Lines 174-175** repeat the docstring of `graph_map.py`: the 16,000-byte cap is at `:17` and `:45`, and the sutra-glyph-as-image finding at `:18-20`. Line 174 also repeats row Q5 of this same note (line 157). I replaced it with a pointer.
- **Line 156 (row Q4)** repeats the numbers in `graph_map.py:14-17`. I kept it because it is the answer to Q4, but it could point to the docstring instead.
- **Lines 64-65** repeat `MISSION_STATE.md:3-4`. They are Max's quoted words, so I kept them.
- **Line 17** repeats the `VAULT.md:16` row. That is the folder's index, so I kept it.

## Claims that no longer match the repo

**Lines 161-165** are out of date:
- The `max` stack (`loadout/stacks/max.txt:5-6`) is `stack full` plus `deny.base`, so it carries G2, G3, G4 and G6 together, just like `knowing`. The note says only `knowing` does.
- `project` is `stack guarded` plus `deny.base` (`project.txt:2-3`), so it carries G2 and G3 as well. The note leaves it out of that list.

Other claims:
- **Line 94 (as of 2026-11-17):** `rebuild.notice` and `prototype.base` are now pieces (`guarded.txt:11`, `README.md:40`). Whether `PIECES.md` lists them now is NOT CHECKED. The line is dated, so I left it alone.
- NOT CHECKED:
  - the `memory.base` flags on line 146;
  - that `benchGHM.py --map` writes `pieces.canvas`;
  - that the checkup refuses a code file without a docstring;
  - every PC-side claim (deny counts, commits on other repos).

## Diff

```diff
--- a/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md
+++ b/workshop/vaults/perm handoffs/2026-11-17_2136_84eac287_tokeneconomizer-caveman-cross.md
@@ -44,3 +44,3 @@
-- **Max's rule, found in code** (`loadout/kits/plugins/plugins.lean/install.py:10-12`): a plugin stays on
+- **Max's rule, found in code** (`loadout/kits/limit/plugins/plugins.lean/install.py:10-12`): a plugin stays on
   unless it gets in the way of a GithubMaster piece, and its token cost is never by itself a reason to
   switch it off.
@@ -161,5 +161,6 @@
-Which stack carries which goal (from `loadout/stacks/*.txt`): G2 and G3 in guarded, judged, full and knowing
-(`dupes.graph`, `graphify.base`, the map in full and knowing); G4 in guarded and judged (gate, rules, layout)
-and in lean, knowing and project (deny); G6 in full and knowing (`memory.base`); G1, G5 and G7 are the bench
-and GithubMaster's own checkup, not pieces. No stack carries G2, G3, G4 and G6 together except knowing,
-which has the deny rules but not the gate.
+Which stack carries which goal (from `loadout/stacks/*.txt`): G2 and G3 in guarded, judged, project, full,
+knowing and max (`dupes.graph`, `graphify.base`, the map in full, knowing and max); G4 in guarded, judged and
+project (gate, rules, layout) and in lean, knowing, project and max (deny); G6 in full, knowing and max
+(`memory.base`); G1, G5 and G7 are the bench and GithubMaster's own checkup, not pieces. Of these, only
+knowing and max carry G2, G3, G4 and G6 together, and both have the deny rules but not the gate.
@@ -169,7 +170,6 @@
 Max: "perfect the token savings from Graphify and our whole workflows and systems". What was measured is in
-the docstring of `loadout/kits/graphify/graphify.base+map/graph_map.py`. Changed:
+the docstring of `loadout/kits/find/graphify/graphify.base+map/graph_map.py`. Changed:
 - The map asks for `graphify query ... --budget 600` and says the 52 KB skill is not needed to ask the graph;
   names defined in 3 or more files are left out; the cap reserves its opening lines' real size. On master as
   `cd6e44b`.
-- The map's cap is 16,000 bytes (Max), with up to 40 names a file: every file and every telling name, 10.8 KB.
-  Sent as an image (sutra-glyph) it would cost more than text at a legible size; it stays text.
+- The map's cap and the image trial: Q5 above, and the same docstring.
```
