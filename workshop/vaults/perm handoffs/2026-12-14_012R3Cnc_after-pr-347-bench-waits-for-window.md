# Handoff: after PR 347; the helix bench still waits for the plan window

Written 2026-12-14 by session 012R3CncuErjcuyqaTJUhDYJ (PR 347 merged, brain PR 66 merged).

## Done (PROOF.md, round "after PR 307's handoff")
- fractal `exam` + `where-exam.txt` (28 where-is questions, odd = dev, even = held out): held out 5/14 -> 8/14.
- graph_fresh: a subagent says one line when it skips a needed rebuild.
- checkup: drive-letter paths in .mcp.json; brain's graph_fresh.py differing from loadout's (the last `if said:`
  block is ignored: brain prints to the owner only, Max 2026-12-05).

## Left, in order
1. Bench helix, helix-recipes vs soup-champion (command in the 2026-12-13 handoff). Probe 2026-12-14 06:40 UTC:
   seven_day 88%, over --plan-stop 70%. Do not override; run it after the window resets. Then `soupGHM.py
   calibrate`, `proven helix`; a winner gets its own name, default only with Max's yes.
2. fractal: the held-out misses (soupGHM, renames.txt, hook_time, PIECES.md, install.sh, cloud-setup.sh) are words
   in a file's text, not its name or gist. Next step to try: index each file's first heading/docstring line words
   (they are in the gist only when short). Tune on `--part dev` only; report `--part held`.
3. graph.json (28 MB) is not tracked by git: shrinking it buys load time only (fractal build 4.4 s). Lower value
   than 1 and 2.
4. One cross-repo root card (GHM + brain + deck): measured, not built.

## Watch
- Master moves fast: PR 347 needed master merged in 4 times; each conflict was two new selftest lines at the end
  of benchGHM's selftest list. Add new lines mid-list, not at the end.
