<!-- rank 38; operator graft (L3); generation 1; parents: idea:RamDiscussion x piece:conflict.markers; roots: idea:RamDiscussion, piece:conflict.markers; fitness 0.2656 = novelty 0.58 x heredity 0.389 x (0.6 + density 0.424) x (1 + outcross 0.15) -->
# conflict
Install the conflict-marker check (conflict_markers.py): no merge-conflict marker left in a tracked file.

    python <GithubMaster>/loadout/checks/conflict/conflict.markers/install.py <repo>

Copies conflict_markers.py and kits/hookkit.py to .claude/hooks/ and adds one line to config/checks.txt (and
the gate, if it is not there). Stacks on anything. Safe to run again.

## grafted scion from idea:RamDiscussion
Good question. I'll answer from what actually cost time and tokens tonight, not a generic list. For the Claude Code side, I'm checking current features with the official-docs agent so I don't recommend anything that doesn't exist:

● claude-code-guide(Claude Code integration options lookup)
Backgrounded agent (↓ to manage · ctrl+o to expand)

I'll check whether gh is actually installed but just missing from my shell's PATH, since the task file says it's set up but my shell couldn't find it.

  Ran 3 shell commands

Found a quick win: gh is installed and logged in as max0wellseltzer-wow, at C:\Users\Max\AppData\Local\Programs\gh\bin\gh.exe. It just isn't on the PATH my shells inherited, probably because this Claude Code process started before it was installed. With the full path I can already query your GitHub repos and Actions runs; restarting Claude Code would make plain gh work everywhere.

I'll give you the full recommendation once the documentation check comes back, and check_all is still queued for 07:15. Both are running in the background.

✻ Waiting for 1 background agent to finish

> add gh to my PATH for you
