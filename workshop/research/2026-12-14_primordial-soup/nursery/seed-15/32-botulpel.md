<!-- rank 32; operator conjugation (L3); generation 1; parents: idea:RamDiscussion x piece:nap.stale; roots: idea:RamDiscussion, piece:nap.stale; fitness 0.2651 = novelty 0.452 x heredity 0.482 x (0.6 + density 0.459) x (1 + outcross 0.15) -->
# stassion
Install the nap.stale script (nap_stale.py): lists card files with no commit in N days.
python <GithubMaster>/loadout/checks/nap/nap.stale/install.py <repo>
Copies nap_stale.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Its selftest is the proof:
`python -S -B nap_stale.py --selftest`. Safe to run again.

## plasmid from idea:RamDiscussion
Good question. I'll answer from what actually cost time and tokens tonight, not a generic list. For the Claude Code side, I'm checking current features with the official-docs agent so I don't recommend anything that doesn't exist:

● claude-code-guide(Claude Code integration options lookup)
Backgrounded agent (↓ to manage · ctrl+o to expand)

I'll check whether gh is actually installed but just missing from my shell's PATH, since the task file says it's set up but my shell couldn't find it.

  Ran 3 shell commands

Found a quick win: gh is installed and logged in as max0wellseltzer-wow, at C:\Users\Max\AppData\Local\Programs\gh\bin\gh.exe. It just isn't on the PATH my shells inherited, probably because this Claude Code process started before it was installed. With the full path I can already query your GitHub repos and Actions runs; restarting Claude Code would make plain gh work everywhere.

I'll give you the full recommendation once the documentation check comes back, and check_all is still queued for 07:15. Both are running in the background.

✻ Waiting for 1 background agent to finish

> add gh to my PATH for you

I'll add it to your user PATH, which needs no admin rights and is easy to undo. First checking it isn't already there, so nothing is duplicated:

  Ran 1 shell command

Nothing needed adding: gh is already on your user PATH. The installer put it there correctly. The catch is that environment changes only reach programs started after them, and this Claude Code session (and its shells) started before gh was installed, so we're running on an old copy of PATH.

- Fix: restart Claude Code. Every new session will have gh.
