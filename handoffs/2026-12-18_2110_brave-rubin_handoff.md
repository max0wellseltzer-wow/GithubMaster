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
1. Read master CI on 47d030e4 (or the newest master):
   `gh api "repos/max0wellseltzer-wow/GithubMaster/commits/47d030e4/check-runs?per_page=100" --jq '.check_runs[] | "\(.name) \(.conclusion)"'`
   Most likely red, if any: `native hooks (windows-latest)` (read_once's ro_realpath uses fs::weakly_canonical and was
   never run on Windows; Python's os.path.realpath there may spell a missing path differently). Fix in
   loadout/plugins/native/find.cpp, prove with `python -B loadout/plugins/native/parity.py --only read_once`.
   A red `checks` row: run `python -B workshop/bench/verifyGHM.py` and fix what it names.
2. PR 469 (one memory note, plus this handoff) is a draft; mark it ready and merge it once green, if Max agrees.
3. The `stack deck` row in workshop/bench/STACKS.md is the last proven one, kept: re-prove it on a PC with deck
   (`python -B workshop/bench/benchGHM.py --stacks --only deck`).
4. law.edge is not benched and in no stack. Once it has run a while, name it a holder of article 0 in
   CONSTITUTION.md (strength `checked`, name `reply`) and consider adding it to `quality` or `max`.
