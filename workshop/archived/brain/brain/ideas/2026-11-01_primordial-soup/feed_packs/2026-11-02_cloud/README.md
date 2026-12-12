# Feed pack 2026-11-02_cloud (optional)

Built by the cloud twin (session 012R3CndyNBBXGPijAXv7fvx) on branch `main-wtsosz`. Nothing reads it until the desktop applies it. The desktop's main wins on any conflict. No model was called to build it.

## 1. New objects: `objects.json` (119)
Real files the soup has never seen. All 130 objects in facts.json had been used at least once. The fact sheets come from forge2's own `fact_sheet`, which reads heads and counts only.

| Track | Objects | Pool it was drawn from |
|---|---|---|
| autotrade | 54 | 462 files in tv-forge, tv-lens, tv-exec, tv-desk, plans |
| memory | 41 | all 41 in shared/*.jsonl, brain/handoffs, brain/_me, factory/record |
| general | 24 | 24 of 25 in brain/savings, brain/ideas |

Autotrade was the thinnest track before (28 of 130), so it gets the largest share now. The submodules (tv-core, tv-screener and the rest) were not checked out in the cloud, so none of their files are in the pack. On the desktop, adding those submodules to `POOLS` in `feed_pack.py` and running `python feed_pack.py build <name>` would feed them too.

Apply: `python feed_pack.py apply 2026-11-02_cloud`. It backs up facts.json, adds only keys that are missing and still exist on disk, and never overwrites a key.

## 2. Harness folders the writers never draw from
`harness_file()` in forge2.py picks only from roles-science, roles, older-versions, code-rules, harden, create, stay-honest, stay-on-goal and revive. These folders are never used:

| Folder | Files |
|---|---|
| max-rules | 32 |
| outside-projects | 37 |
| projects | 23 |
| start | 8 |
| audit | 3 |
| discover | 3 |
| trade | 1 |

Adding them is a one-line edit to the list in `harness_file()`. I left it to the desktop because forge2.py on main has changed since this branch split off.

## 3. Reactors that ran least (fates in the ledger at the cloud fossil)
fascination 17 and goal-drift 35, against register 94 and negative-space 80. If the soup should spread more evenly, give these two more weight in `MIX`. That is a choice for Max or for the living judge, not a brake.

## 4. What the living eye killed (20 of the 627 re-judged, 5 kept)
These are writer notes only. None of them is an automated judge.
- **Same job as the nearest library skill**, even with a new file name.
- **Unrelated counts glued into one skill.**
- **One-time findings** written up as a method. "No file records X" is true once and then done.
- **Exercises on empty or trivial inputs** ("rehearse the loss of a 0-byte file").
- **Logic that misgrades its own claim.** One counted `tv-` mentions as projects, and quality-kit has no `tv-` name.
- **A wrong prior.** One flagged lean-reader for having Write, which it has by design.

The kept ones each tested a claim someone relies on: duplicate keys before a sum, how stale a file is, completion claims with no witness, whether compaction flips outcomes, and whether a question was already answered before asking Max again.

## 5. Draft ruling
`D203_draft.md` holds the D203 line this branch wrote for your answers ("Live Claude, Max spot-checks"; "Re-judge them"). The review gate holds DECISIONS.md changes for Max, so it is not filed on this branch. Number and file it on the desktop if you want it.
