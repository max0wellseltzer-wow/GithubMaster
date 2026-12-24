# Primordial soup (2026-12-14)

Max: "brainstorm and feed a primordial soup version of githubmaster to see what is birthed and play with it",
then "make it a byte level-atom level soup", 22 ways to cross-breed, 55 skills, deck, his idea files, saved
workflows. Two engines came of it. The older gene soup (`workshop/bench/soupGHM.py`) breeds whole presets from bench rows;
these go below the pieces, to atoms.

| file | what |
|---|---|
| `primordial.py` | HISTORY soup: hook organisms made of atoms (`streak>=2`, `since_fix<25`, `top=loadout`...) judged by git history: does a fix follow the edits they fire on? Train on the older 70% of 24,539 edit events, judged on the newer 30% |
| `matter.py` | MATTER soup: GHM (155 organisms), deck (440), 55 brain skills, 14 of Max's idea files, ground to L0 bytes / L1 words / L2 lines / L3 organs; bred by 22 operators; judged at the byte level (zlib NCD) for novelty and heredity; gray goo dies at birth |
| `PROMPT.md` | the prompt Claude wrote for itself from Max's prompts, and carried out |
| `FASCINATIONS.md` | the winners, under five kinds of fascination |
| `WORKFLOW.md` | how to run it all again; the saved workflow is `.claude/workflows/primordial-soup.js` |
| `LINEAGE.jsonl` | birth records (brain's lineage-ledger format): what was built, from which parents, by whose choice |
| `soup-*.json`, `run-*.log` | the four history boils; `matter-*.json` and `nursery/` the matter boils (nursery = seed 7's top 40, one per family) |
| `births/mizueth.py` | the history champion hatched as a draft PostToolUse hook; now the opt-in piece `loadout/checks/streak/streak.return` (backtest in its README) |

## What was found

**History soup, 4 seeds, ~12,000-13,500 organisms lived per seed; 48-54 of 60 species heads held on the future.**
Every seed converged, on its own, on the same core gene: `streak>=2` (the file was edited two or more times in the
last ten commits). Champions, held-out (future) numbers, base rate 1.5%:

| seed | champion | DNA | future fires / fixed | lift (95% lower bound) |
|---|---|---|---|---|
| 1 | mizueth | added>=4 & streak>=2 | 136 / 24 (18%) | 8.1x |
| 2 | miloosh | age>=5 & streak>=2 & top=workshop | 151 / 26 | 8.1x |
| 3 | torzuvex | added>=3 & streak>=2 | 149 / 27 | 8.5x |
| 4 (fed words) | phidramox | added>=3 & churn50>=2 & streak>=2 | 149 / 27 | 8.5x |

Alone, `streak>=2` holds 6.9x on the future; a fix within the last 25 commits (`NOT since_fix>=25`) 2.9x. Read: a
file a session keeps coming back to is a file about to be fixed. What it is not: proof that a warning helps; that
is the bench's question (`births/mizueth.py` is the draft to bench). Live, the hook cannot see commit-level atoms
(`added`), so it fires on `streak>=2` alone.

**Matter soup.** Seed 7: 10,079 children born over 15 generations, 9,794 culled, 735 died of size, 146 of
duplicated lines, 17 of GRAY GOO (a child that copied or wrote itself). Two lessons the soup taught its maker:
- *Inbreeding* (first boil): inversions of inversions were far from the food and near their parent, so they scored
  as both novel and hereditary and took 123 of 160 places. Fixed: heredity against the roots, novelty against the
  living, no operator above 3/22 of the places. Goodhart's law, in a petri dish.
- *Bytes cannot judge meaning*: NCD still ranks reshuffled code high. The Fascinate and Kill stages (an agent, then
  a skeptic) do that, by hand here and in the saved workflow.

**Built from the soup**: `loadout/checks/claims/claims.files` now sends back a reply that points at `path:N` past
the end of the file (child of claims.files x deck's remember/anchors.py, operator epigenetic). Red first, then
CLAIMS.FILES OK.

**Library tools used on the output**: skill-maestro picked the starting tools (cross-breed, word-sex,
evolution-arena, gray-goo-guard, lineage-ledger); gray-goo-guard scanned this folder (its 4 KILL findings were the
detector's own pattern and selftest bait, marked `gray-goo: allow`; REVIEW left on hook-template text);
lineage-ledger keeps `LINEAGE.jsonl`.

## Run it

```
python -B primordial.py run --seed 1            # ~1 min; atoms: `primordial.py atoms`; one organism: `probe NAME`
python -B matter.py boil --seed 7 --gens 15     # ~1 min; `matter.py operators` lists the 22 and their pairings
python -B primordial.py --selftest; python -B matter.py --selftest
```
A shallow clone sees only its own history: `git fetch --unshallow origin` first. matter.py finds deck and brain
beside GithubMaster (or in /home/user) and Max's idea files in `--ideas DIR`.
