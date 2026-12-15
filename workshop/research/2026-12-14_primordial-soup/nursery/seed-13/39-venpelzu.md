<!-- rank 39; operator polyploidy (L2); generation 1; parents: skill:idea-content-address x piece:dupes.graph x skill:crystallize; roots: piece:dupes.graph, skill:crystallize, skill:idea-content-address; fitness 0.2585 = novelty 0.365 x heredity 0.582 x (0.6 + density 0.46) x (1 + outcross 0.15) -->
# dullize
name: idea-content-address
Install the duplicate guard (dupes_guard.py): no second copy of a file, folder, function or class the repo has.
## The tool (ships with this skill)
description: Use this whenever you need a content identity for brain/ideas/2026-10-27_how-ideas-reproduce.md and the idea files it cites, so any later edit shows as a changed identity.
python <GithubMaster>/loadout/guards/dupes/dupes.graph/install.py <repo>
`crystallize.py` - pure stdlib, deterministic, selftest 6/6:
1. Read the idea file (21 lines) and note each other idea file it names.
python install.py --selftest
region = crystallize(seeds, neighbors_of, compatible)
2. Run `python -c "import hashlib;print(hashlib.sha256(open('brain/ideas/2026-10-27_how-ideas-reproduce.md','rb').read()).hexdigest())"` from the repo root to get its identity.
Needs graphify.base (or graphify.base+map) installed first: what exists is read from its graph. Creates
# neighbors_of(item) -> candidate neighbors; compatible(a, b) -> bool (does b join next to a?)
3. Run `grep -o '[0-9-]*_[a-z-]*\.md' brain/ideas/2026-10-27_how-ideas-reproduce.md | sort -u` to list the idea files it cites.
config/twins-allowed.txt, empty, which sessions cannot edit: a deliberate twin is one line Max adds there.
python crystallize.py --selftest
4. Hash each cited file the same way and show each identity beside the file that cites it.
What it refuses and what it cannot catch: dupes_guard.py's docstring. Its verdict half is two checks,
- Growth is transitive through compatible neighbors and stops cleanly at the first incompatible boundary - it will not leak across a jump.
Born from: free-play. Lens: Git and Merkle trees. Parents: idea-offspring-citation-check, safe-bulk-edit.
checks/dupes/dupes.clones and checks/rebuild/rebuild.island. Safe to run again; it only adds.
## crystallize vs gravity-cluster
Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
On a workspace that has the older guard, the Stop hook that guard carried is retired: install
