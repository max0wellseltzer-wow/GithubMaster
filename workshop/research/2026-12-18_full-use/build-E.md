# Builder E report (skills #29-#40, #20, #65-#71, #77), 2026-12-18

#77 BUILT workshop/bench/fulluseGHM.py : `python -B workshop/bench/fulluseGHM.py --selftest` → fulluseGHM selftest OK
    Cycle 0 baseline, `python -B workshop/bench/fulluseGHM.py` → stacked 44.0% 240/546, benched 41.0% 224/546,
    hooks 51.9% 27/52 (2 transcripts), skills 0.0% 0/49, deck 2.9% 5/172 → OVERALL 28.0% (mean of 5 measured parts of 5)
    Hooks = commands whose event (+tool matcher) occurred in a transcript with cwd in the repo (harness runs them all);
    parts with no evidence print n/a and leave the mean (`--repo /home/user` → hooks n/a: no hooks there).
#65-#71 BUILT loadout/skills/health/ghm-strings/ (ghm_strings.py + ghm-strings.base) : `python -B loadout/skills/health/ghm-strings/ghm_strings.py --selftest` → ghm_strings selftest OK
    each run: unbenched → 322; events → 16 SessionStart / 9 Stop / 8 PreToolUse; hookbytes → 4155 subagent_start.py;
    doctorall → no tracked workspace (ghm list empty); morning → not saved: add --save. No jq needed; falls back to
    `python -B loadout/ghmGHM.py` when `ghm` is not on PATH (#69/#70).
#20 BUILT loadout/skills/setup/librarian-install/ (librarian_install.py + SKILL.md) : `... librarian_install.py --selftest` → librarian_install selftest OK
    No brain here: `librarian_install.py find handoff` → exit 3 "no skill library here: attach the brain repo ...".
    Sharper than the idea: refuses [found] skills, skips evals/, `remove-session` takes out what it put in.
#29 BUILT loadout/skills/carry/ghm-start/ghm-start.base : `python3 loadout/skillsGHM.py check` → check: ok (282 skills)
#30 BUILT loadout/skills/cost/leak-hunt/leak-hunt.base : `ghm clinic <repo> --only pulmonologist,gastroenterologist,orthopedist` → CLINIC CLEAR (pulse here: no session transcript)
#31 BUILT loadout/skills/setup/piece-pick/piece-pick.base : `receiptsGHM.py | head` → counts: COSTS 1, RECEIPT 3, never run 451, no receipt yet 96
#32 BUILT loadout/skills/setup/stack-tune/stack-tune.base : `ghm plan /tmp max --without doctor.base` → PLAN ONLY ... measured (STACKS.md, benchGHM): holds ✓
#33 EXTENDED loadout/skills/carry/shutdown-ritual/shutdown-ritual.deck (variant of shutdown-ritual) : skillsGHM check → ok
    Found: `deck handoff` with no text SAVES an empty note (it did: "handoff saved as note handoff-GithubMaster"); the
    skill warns against it. The next real `deck handoff` overwrites that note.
#34 BUILT loadout/skills/bench/bench-it/bench-it.base : benchGHM docstring `--stack`, `--selftests` read; checkupGHM run → no fault naming my files
#35 BUILT loadout/skills/health/brace-audit/brace-audit.base : `deck lace uptake --days 30` → never used: 40 braces that are on
#36 BUILT loadout/skills/health/clinic-fix/clinic-fix.base : `ghm clinic --only coroner` → CLINIC CLEAR
#37 BUILT loadout/skills/setup/away-pack/away-pack.base : `python -B loadout/awayGHM.py --help` → usage: ghm away [--repo] [--max-usd] [--max-tokens] [--max-minutes] [--plan-stop] task
#38 BUILT loadout/skills/guards/surface-guard/surface-guard.base : `python -B workshop/bench/surfaceGHM.py` → exit 0 (one diff shown from another builder's change)
#39 EXTENDED loadout/skills/forge/skill-dupe-check/skill_pairs.py + skill-dupe-check.merge : `skill_pairs.py --selftest` → skill_pairs selftest OK
    run → 4 cross-idea pairs at overlap >= 0.3 (top: prune-connectors-named ~ tool-diet-cut 0.37)
#40 BUILT loadout/skills/setup/explain-ghm/explain-ghm.base : `ghm contract | grep -cE '^#|^\| `ghm'` → 43
All 14 skills ticked in loadout/skills/BACKLOG.md section N. Install proof: `skillsGHM.py install <scratch repo> ghm-start
ghm-strings librarian-install skill-dupe-check-merge` → installed 4 ({{GHM}} resolved to this clone).
checkupGHM: 42 checks, 10 faults, none in my files (map: other builders' new pieces; contract: ghm fit/prune rows).

WIRING:
- workshop/bench/README.md: add a row for fulluseGHM.py (the "10% → 100%" meter); I did not edit it (another builder's diff is in it).
- workshop/maps/DEEPER.md "Tools we have": row "how much of GHM is in use, one %" → workshop/bench/fulluseGHM.py.
- Install into this repo's .claude/skills (small set, per its README): ghm-start, ghm-strings (others stay in the catalogue).
- Deck board / `ghm brief` could print the fulluse OVERALL line at start (#77 "put it on the board"); not wired.
- The empty Deck handoff note "handoff-GithubMaster" from my test: overwrite with the integrator's real handoff.
