# What Autotrade is (for a session that has only the brain)

Copied facts, checked against the files on 2026-10-27. If the live files disagree, the live files win. If they are
gone, the copies in `_me/` are the backup: `DECISIONS.md` (Max's rulings; it outranks every CLAUDE.md),
`root-CLAUDE.md`, `projects/*-CLAUDE.md` and `RESTART-newest.md`. `snapshot.ps1` refreshes them.

## Who and what
- Max is the owner. GitHub: max0wellseltzer-wow. Repo: https://github.com/max0wellseltzer-wow/Autotrade (root on main).
- Autotrade is falsification-first trading research: find trading edges, then try hard to kill them before
  believing them. It lives at `C:\Autotrade` on Max's PC (Windows 10, 4 CPUs, 3.9 GB RAM).
- The build plan is `plans/PLANactive.md`; phase 3's cards are in section 26.

## The projects
- Git submodules (each one is its own repo; the root stores a pointer to one commit):
  tv-core (shared code), tv-screener, tv-harvest, tv-ledger, tv-forward, tv-tests, tv-lab, tv-guard, tv-shapes,
  quality-kit (an experiment) and tv-blend (the strategy-building toolkit).
- Plain folders of the root repo: tv-lens, tv-forge, tv-desk (an experiment) and tv-exec (order execution; its paper and
  live limits are in `tv-exec/limits.toml`).
- Also in the root: brain/ and living_prompts/ (plain folders), and data/, shared/, tools/, plans/.
- Each project's own rules: `_me/projects/<name>-CLAUDE.md`. Its tests: `<project>/tests.json`.

## The mailbox
- GitHub issue #41 in max0wellseltzer-wow/Autotrade is the mailbox between Claude sessions on the PC and in the cloud.
- Post after every change: `gh issue comment 41 --body "<what changed and the commit shas>"` (run gh in Bash).
- House header (mailbox-post skill): the first lines are `FROM:`, `TO:`, `TOPIC:` and `NEEDS:`, each on its own line;
  `skill-library/mailbox-post/scripts/mailbox_post.py` checks it and the secret scan before sending. Footer: the
  commit shas. Many recent posts use a shorter "From PC session <id> (date):" line instead.
- Read the newest: `gh issue view 41 --comments`, then read only the last few comments.

## Where to look next
- Live market data (what is in use, allowed logins, what is banned): `LIVE_DATA_STATUS.md` in the root.
- How to land a change: `landing.md` (next to this file).
- What is happening right now: `autotrade-now.md` (written by snapshot.ps1) and the newest #41 comments.
