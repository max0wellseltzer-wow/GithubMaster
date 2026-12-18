---
date: 2026-12-18
branch: claude/brave-rubin-yphhn7
---
# Handoff: law.edge merged (PR 456); master CI on 47d030e4 not yet seen green

PR 456 merged at 47d030e4 on local proofs only (verifyGHM `VERIFY OK`, native parity 1198 events OK, fuzz 20 seed 1 OK,
CI-flag build clean). Master kept moving, so it was merged before its own CI ran. What it carried:
law.edge (loadout/checks/law/law.edge, live as a PostToolUse switchboard slot), doctor untwin() reading the
switchboard, benchGHM.carried FOLDED_INTO (graph_fresh into graph_map) with STACKS.md full/max proven again and the
stack deck row kept, and native find.cpp read_once ported (realpath key, kept text, difflib SequenceMatcher port).

Open, in order:
1. Master CI on 47d030e4, read 21:30 UTC: green on ubuntu (checks 3.11-3.14, native hooks, install), native hooks
   windows, install windows, apps, desktop. macOS jobs were still queued: read them
   (`gh api "repos/max0wellseltzer-wow/GithubMaster/commits/47d030e4/check-runs?per_page=100" --jq '.check_runs[] | "\(.name) \(.conclusion)"'`).
   `checks (windows-latest)` is red with 5 selftests, and it was red with the same 5 before PR 456 (a4cabd44, 87d0cc80,
   7410b330): doctorGHM.py (case "a graph_serve.py whose job a ~/.claude.json graph server does is not told unrun"),
   recall.dupe/dupe.py, route.pastecap (install.py, route_pastecap.py: "existing path not made absolute"),
   route.reader/route_reader.py (TypeError: 'NoneType' object is not subscriptable). Windows paths, most likely; fix
   on a Windows PC or from the CI log, job checks (windows-latest, python 3.12).
2. PR 469 (one memory note, plus this handoff) is a draft; mark it ready and merge it once green, if Max agrees.
3. The `stack deck` row in workshop/bench/STACKS.md is the last proven one, kept: re-prove it on a PC with deck
   (`python -B workshop/bench/benchGHM.py --stacks --only deck`).
4. law.edge is not benched and in no stack. Once it has run a while, name it a holder of article 0 in
   CONSTITUTION.md (strength `checked`, name `reply`) and consider adding it to `quality` or `max`.
