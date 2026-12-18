# Builder brief: turning IDEAS.md into working parts (2026-12-18)

Max: "do this thru the 77 now ... expend full imagination and creativity". You are one of 7 builders working at the
same time in /home/user/GithubMaster (and /home/user/deck for builder C only). Your ideas are listed in your prompt.
Read `workshop/research/2026-12-18_full-use/IDEAS.md` for each of your ideas (its text, the Crucible verdicts and
any "extend X" prior art). Ideas marked DISCARD (#13, #24, #60) are not built.

## Rules (all builders)
1. **Extend, never rebuild.** `workshop/maps/DEEPER.md` "Tools we have" names the file to extend. Before any new
   file: `graphify query "<words>" --budget 600` and `grep -rl` for the job. GHM's dupes/rebuild checks refuse twins.
2. **Piece shape.** A new piece: `python -B workshop/build/makeGHM.py piece kits/<group>/<thing>/<thing>.<variant> "<one sentence>" [--hook Event]`,
   then fill its TODOs per `python -B workshop/build/makeGHM.py steps piece` (docstring with cost "measured" or
   "not measured", the work, a `selftest()`). Standard-library Python only. Settings only through `loadout/settings_merge.py`.
   The new kit group for glue between GHM, Deck and graphify is `loom` (`loadout/kits/loom/...`): add its row to
   `loadout/kits/README.md` only if you are builder C (C owns that file).
3. **Proof first** (Keystone): every part you build has a selftest that fails without the change. Run
   `python -B <piece>/install.py --selftest` (must print OK) and `python -B workshop/bench/checkupGHM.py` (no fault).
4. **Do NOT edit**: `.claude/settings.json`, `loadout/stacks/*.txt`, `workshop/maps/PIECES.md`, `CONTRACT.md`,
   `config/checks.txt`, `config/twins-allowed.txt`, another builder's files. Do NOT run `benchGHM.py --map`,
   the gate, or git commit/push. The integrator wires settings and stacks, rebuilds the map and commits.
   Need wiring? Write it in your report ("add piece X to stack Y", "settings hook ...").
5. Every number in your report comes from a command you ran (Crucible Phase 1). Say "not run" otherwise.
6. Imagination is wanted: where an idea can be made sharper, smarter or better joined to other pieces, do that, and
   say what you changed from the idea as written.
7. Can't build something honestly (needs Max's PC, a GUI, money, a secret)? Build the part that can be built
   (a script, a dry-run, a design file next to the code) and mark it DESIGN-ONLY with the exact blocker.

## Report (your final message, and the same text in `workshop/research/2026-12-18_full-use/build-<LETTER>.md`)
One line per idea: `#N STATUS path : proof command → its last output line`. STATUS is BUILT, EXTENDED, WIRING-NEEDED,
DESIGN-ONLY or SKIPPED (with the reason). Then a `WIRING:` list for the integrator. At most 60 lines.
