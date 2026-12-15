# Branches with work not on master (checked 2026-12-05)
How checked: for each of the 36 branches, its own commits (`git log --no-merges origin/master..origin/B`) were compared with `origin/master`: files added by those commits (same path, moved, or gone), added lines found anywhere on master, bench rows, and the key features by name; read-only git.

Counts: 13 LOST, 20 ALREADY-IN, 2 STALE, 1 UNCLEAR.

Three big tips (`focused-mccarthy-an6631`, `loving-tesla-77vzri`, `festive-fix-wake-probe-race`) contain most of the small LOST branches below as ancestors. They are siblings with overlapping lost files, so rescue them in the order given in "How to rescue".

| Branch | Last commit | Verdict | What it holds (short) | Suggested next step |
|---|---|---|---|---|
| claude/focused-mccarthy-an6631 | 2026-12-04 | LOST | 211 own commits, a superset of bold-archimedes, charming-pasteur, compassionate-wozniak, lucid-hamilton, optimistic-ride. About 80 files not on master: situations.router, hard exam, preflightGHM, levers/stacks lists, bench tools (hook_canary, memory_plant, pair_verdict, wire_stub), 1000-ideas research, 6 handoff notes, race/long-cheap presets, memory.fractal and error-atlas fixes | Rescue first: open a PR, resolve conflicts against master, then check the other two tips for what this one lacks |
| claude/loving-tesla-77vzri | 2026-12-04 | LOST | 186 own commits, same base as focused-mccarthy plus salvage: unsaved.push kit, explain exam and its bench rows, wake_probe, prove-then-fix evals, exam reference patches | Rescue after focused-mccarthy; take only what it adds (unsaved.push, explain-exam, wake_probe, rows) |
| claude/festive-fix-wake-probe-race | 2026-12-03 | LOST | 177 own commits: wake.probe lock and Windows selftest fixes, caveman SKILL rule, STACKS rebuild, same lost set as the two above | Rescue last; take the wake.probe and Windows commits (cherry-pick) |
| claude/sweet-mayer-zdmuzr-pieces | 2026-12-04 | LOST | 9 commits: breedGHM.py pipeline, about 300 pieces built from bred cards 023-306 (assay, nap, dusk, route, recall, lift, cache, spend...), six stacks, three draft presets. About 270 files exist nowhere on master | Open a PR; run the bench and checkup for the 490 install.py pieces before merge |
| claude/sweet-curie-sd28vd | 2026-12-05 | LOST | 37 commits: jobGHM and bench jobs, gate.still, compact.haiku, run.long, lean-chat default preset, race presets, dupes guard option D (live names), ticket 22 results | Open a PR now (newest work, dated today); expect dupes-gate and PIECES.md conflicts |
| claude/bold-archimedes-hpras6 | 2026-11-27 | LOST | 19 commits: 22-levers bench, subagents.lean, 34 orphan pieces in five stacks, race presets, skills.base lamp. Contained in focused-mccarthy, loving-tesla and festive-fix | Skip if one of those is rescued; else open a PR |
| claude/compassionate-wozniak-sl35ut | 2026-11-28 | LOST | situations.router: 12 short harnesses, a hook that picks one per prompt, corpus and model; twins-allowed entry | Contained in the three tips; rescue there. Note `config/twins-allowed.txt` is Max's |
| claude/charming-pasteur-cn3ms5 | 2026-11-28 | LOST | 12 commits: prove-then-fix skill evals and references, 1000 checked ideas (research), loadout apply/presets/settings_merge, bench arms ranking | Contained in the three tips; rescue there |
| claude/lucid-hamilton-y1lia5 | 2026-11-28 | LOST | leanp hint hook (leanp_suggest.py) and the hard exam (workshop/bench/hard); leanp itself is on master | Contained in the three tips; rescue there |
| claude/optimistic-ride-9q3lvv | 2026-11-28 | LOST | budget-lean preset, 180 usage rows and 30 exam rows (headroom task, haiku), handoff note, cache.handoff repeat fix | Cherry-pick the bench rows (no row is on master) |
| claude/headroom-next | 2026-12-04 | LOST | Headroom audit and edge exams (toml, hidden tests, reference patches) with what bare scored; 56 usage rows, 10 exam rows | Open a PR; small and clean (3 commits) |
| claude/bench-rows-dec4 | 2026-12-05 | LOST | Bench rows only: stub-resume rounds 1-3 and long-cloud-exam rounds (114 usage rows, 17 exam rows, none on master) | Open a PR; append-only rows, low conflict risk |
| claude/yield-router | 2026-12-05 | LOST | workshop/bench/yieldGHM.py (on the branch only), 277 lines: which preset and model gives most right answers per dollar (autosave commits, may be unfinished) | Run its `--selftest`; if it passes, open a PR; else ask Max |
| claude/githubmaster-refactor-932f78 | 2026-11-25 | UNCLEAR | long-cheap preset and compact.base+packet as stackables (Max: "yes more stackables"); master has packet.* pieces instead | Ask Max whether long-cheap is still wanted (it also sits in focused-mccarthy as experiments/long-cheap) |
| leanp-deny-test | 2026-11-25 | STALE | One root commit: a full snapshot of the Nov 25 sweet-curie line plus "subagents.lean decider: wide reading, sonnet lead, 5 v 5 -45%" | Delete; its content is in sweet-curie-sd28vd and bold-archimedes-hpras6 |
| claude/main-folder-leftovers | 2026-11-28 | STALE | Three uncommitted files saved from a container (preset.txt lean-talk, fractal.py, state_packet.py); its own message says not to merge as is | Delete |
| claude/lean-max-ticket | 2026-11-30 | ALREADY-IN | 530 commits of old history; own tip (22-lean-max write-up, 5 new hooks, watch.merge, docs.commands) is on master, paths since moved | Delete |
| claude/amazing-thompson-2v328g | 2026-12-01 | ALREADY-IN | Fleet out (answers, verdicts, ledger), hookkit gh() mirror; all 965 added files are on master at the same path | Delete |
| claude/relaxed-edison-coz07q | 2026-12-04 | ALREADY-IN | Skills catalogue (261 skills, wave 1-3 tests); 1,997 of 1,998 files on master. Only the handoff note 2026-11-28_1722_6eba24b3 is missing | Delete; optionally copy that one note into perm handoffs |
| claude/hopeful-keller-wj7put | 2026-12-04 | ALREADY-IN | Doctor fault fixes, leanp.py/hookkit sync, index.hash longpaths; master has the same fixes. Only 3 error-atlas.jsonl lines differ | Delete |
| claude/blissful-newton-9nnydy | 2026-11-30 | ALREADY-IN | watch.merge installer; master has it | Delete |
| claude/gifted-einstein-wdbvkf | 2026-11-28 | ALREADY-IN | First-start map and root card (fractal hook waits for graph_fresh, CAP 9,500) plus card-locate and fractal-recall skills; all on master | Delete |
| claude/affectionate-meitner-ny0frf | 2026-11-28 | ALREADY-IN | cache.lint selftest Windows timeout fix; master fixes the same flake another way | Delete |
| claude/lean-max | 2026-11-27 | ALREADY-IN | 22-lean-max.md results; on master with updated paths | Delete |
| claude/gallant-noether-a4s5mb | 2026-11-27 | ALREADY-IN | Moves two root handoffs into the perm handoffs vault; both notes are there on master | Delete |
| claude/github-masters-installation-b759c6 | 2026-11-18 | ALREADY-IN | 74 commits of Nov 14-18 work: guards/kits/starts split, rtk.base, plugins.lean, per-PC owner name, worktree fixes; 85% of added lines on master, rest rewritten (STACKS.md is generated) | Delete |
| claude/githubmaster-docs-cleanup-aed2de | 2026-11-18 | ALREADY-IN | loadout/ refactor, mergeGHM, doctor fix, self-guard; on master (91% of lines, loadout/mergeGHM.py present) | Delete |
| claude/graphify-meaning-storage-design-df8efc | 2026-11-18 | ALREADY-IN | Same line plus two mission-2 vault notes; 94% on master | Delete |
| claude/awesome-kepler-334a14 | 2026-11-18 | ALREADY-IN | mergeGHM, doctor fix, bench incidents; 94% on master | Delete |
| claude/dazzling-einstein-f7999e | 2026-11-18 | ALREADY-IN | Same commits as awesome-kepler | Delete |
| claude/herdr-digest-hook-limits-4f8469 | 2026-11-18 | ALREADY-IN | Same commits as awesome-kepler | Delete |
| claude/githubmaster-potential-scope-63c5ac | 2026-11-18 | ALREADY-IN | Bench incidents for the new guards; 94% on master | Delete |
| claude/multi-agent-system-design-2b34f0 | 2026-11-18 | ALREADY-IN | Guard/gate fixes and worktree layout fix; 85% on master, rest rewritten | Delete |
| claude/token-economizer-caveman-cross-232f9c | 2026-11-17 | ALREADY-IN | Guard and gate state fixes; 85% on master, rest rewritten | Delete |
| entry-points | 2026-11-17 | ALREADY-IN | Self-guard, checkup checks, bench --map; 85% on master | Delete |
| claude/gifted-lamarr-1781ec | 2026-11-18 | ALREADY-IN | Worktree and resumed-session map fixes; 91% of lines on master | Delete |

## How to rescue a LOST branch
Never push to master. Open a PR from the branch, or make a rescue branch first when it needs conflict fixes.

1. Open a PR on GitHub (web): `https://github.com/max0wellseltzer-wow/GithubMaster/compare/master...<branch>`
   Example: `https://github.com/max0wellseltzer-wow/GithubMaster/compare/master...claude/headroom-next`
2. If GitHub says it cannot merge (old or divergent history), rescue by hand:
   ```
   git fetch origin
   git switch -c rescue/<name> origin/master
   git merge origin/<branch>        # fix conflicts; keep master's side for generated files, run: python -B workshop/bench/benchGHM.py --map
   python -B workshop/bench/checkupGHM.py     # must print 0 faults
   git push -u origin rescue/<name>
   ```
   then open the PR with the compare link above using `rescue/<name>`.
3. For only part of a branch (the big tips, or bench rows), cherry-pick the commits you want:
   ```
   git log --no-merges --oneline origin/master..origin/<branch>
   git switch -c rescue/<name> origin/master
   git cherry-pick <sha> <sha>      # or: git checkout origin/<branch> -- <path>
   ```
4. Order for the big three: focused-mccarthy-an6631 first, then loving-tesla-77vzri (unsaved.push, explain exam, wake_probe), then festive-fix-wake-probe-race (wake.probe lock, Windows fixes). Rescue sweet-curie-sd28vd and sweet-mayer-zdmuzr-pieces separately; `config/checks.txt` and `config/twins-allowed.txt` are Max's to edit.
5. Delete a branch only after its PR is merged (or Max says the verdict is ALREADY-IN or STALE): `git push origin --delete <branch>`.
