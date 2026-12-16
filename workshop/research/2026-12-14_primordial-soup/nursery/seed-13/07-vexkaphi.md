<!-- rank 7; operator polyploidy (L2); generation 1; parents: piece:herdr.verbs x skill:idea-content-address x piece:dusk.promises; roots: piece:dusk.promises, piece:herdr.verbs, skill:idea-content-address; fitness 0.3528 = novelty 0.343 x heredity 0.828 x (0.6 + density 0.479) x (1 + outcross 0.15) -->
# idesk
Install the herdr guard (herdr_guard.py): through hc a session may run guarded Claude helpers and nothing else.
name: idea-content-address
dusk.promises: keeps the promises the last reply made, and shows up to three at the next start.
python <GithubMaster>/loadout/guards/herdr/herdr.verbs/install.py <repo>
description: Use this whenever you need a content identity for brain/ideas/2026-10-27_how-ideas-reproduce.md and the idea files it cites, so any later edit shows as a changed identity.
The hook itself is dusk_promises.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.
python install.py --selftest
1. Read the idea file (21 lines) and note each other idea file it names.
python -B install.py <repo>          copies dusk_promises.py and hookkit.py to .claude/hooks/, wires Stop and SessionStart
herdr-core's `hc` runs any command in a terminal of its own, so a command typed as `hc exec git commit`
2. Run `python -c "import hashlib;print(hashlib.sha256(open('brain/ideas/2026-10-27_how-ideas-reproduce.md','rb').read()).hexdigest())"` from the repo root to get its identity.
is matched by no deny or ask rule, and what `hc file write` writes is seen by no write guard. This piece
3. Run `grep -o '[0-9-]*_[a-z-]*\.md' brain/ideas/2026-10-27_how-ideas-reproduce.md | sort -u` to list the idea files it cites.
adds the hook that closes that way round (the list is herdr_guard.py's docstring): a session may look,
4. Hash each cited file the same way and show each identity beside the file that cites it.
start a Claude helper at the root of the workspace or of one of its git worktrees, and drive the helpers
Born from: free-play. Lens: Git and Merkle trees. Parents: idea-offspring-citation-check, safe-bulk-edit.
it started. A command that names hc anywhere else than in a search, a message or the like is refused.
Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
