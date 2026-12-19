# Builder F report (2026-12-18, "finish everything"): 12 of 13 BUILT or EXTENDED, #62 DESIGN-ONLY (its blocker is below)

#55 BUILT workshop/bench/fitGHM.py : python -B workshop/bench/fitGHM.py --selftest → fitGHM selftest OK  (deck: frugal + quality + history + probes; each reason carries its measured start bytes)
#56 EXTENDED workshop/bench/retireGHM.py `unheard` : python -B workshop/bench/retireGHM.py --selftest → RETIREGHM selftest: OK  (live: GithubMaster 16 installed, 0 transcripts, so "nothing can be said")
#57 EXTENDED workshop/bench/armsGHM.py `ab next A B [repo] [--write]` / `ab read` : python -B workshop/bench/armsGHM.py --selftest → armsGHM selftest OK  (the ab.txt ledger alternates stacks; each session goes to the newest mark before it; no verdict under 5 sessions a side)
#58 EXTENDED workshop/bench/vaccineGHM.py `--replay TRANSCRIPT [--limit N]` : python -B workshop/bench/vaccineGHM.py --selftest → vaccineGHM selftest ok  (live, this session on `safe`: 81 calls, 8 prompts, refused 0, hooks add 387 bytes, net -387 bytes)
#59 EXTENDED workshop/bench/atlasGHM.py `together()` + ring SVG : python -B workshop/bench/atlasGHM.py --selftest → ATLAS OK (...)  (live into the scratchpad: 2,175 pairs share a stack, the 40 strongest drawn, nodes coloured by bench standing)
#61 EXTENDED workshop/bench/armsGHM.py `live [repo] [--days N]` : python -B workshop/bench/armsGHM.py --selftest → armsGHM selftest OK  ($ per accepted change = transcript $ / commits still on HEAD and not reverted. Live on /home/user: 1 session UNPRICED, because price.py --table reads no price table from this container's claude binary)
#64 BUILT workshop/bench/minerGHM.py : python -B workshop/bench/minerGHM.py --selftest → minerGHM selftest OK  (marks: correction, admission, undo, a third run after failures; prints candidate incidents.txt rows, `--write` appends new ones; live on this session: 0 rows)
#19 BUILT workshop/bench/touchGHM.py : python -B workshop/bench/touchGHM.py --selftest → touchGHM selftest OK  (live: loadout/kits/hookkit.py at depth 1 → breath.ship [systems], watch.ci and watch.merge [orbit] in 0.45 s; says when graph.json is older than HEAD)
#C2 EXTENDED workshop/bench/vaccineGHM.py `--novel [--log]` : python -B workshop/bench/vaccineGHM.py --selftest → vaccineGHM selftest ok  (live on `safe`: novel 1/2, known 7/7. A JWT written to a file gets past secrets.write: a real GAP)
#C3 EXTENDED workshop/bench/forecastGHM.py `score --curve` : python -B workshop/bench/forecastGHM.py --selftest → 24 ok, 0 FAIL  (LEARNING / NOT YET / NO BETTER against a no-change predictor; live: "no settled bets")
#C4 BUILT workshop/bench/ladderGHM.py : python -B workshop/bench/ladderGHM.py --selftest → ladderGHM selftest OK  (live: P-1 6, P0 75, P1 291, P2 166, P3 13, P5 2 of 553; 322 not-benched pieces ranked, stacked ones first. It has no mutation rung, because no per-piece mutation result is kept on disk)
#50 EXTENDED workshop/bench/atlasGHM.py `--snapshot OUT [--status FILE]` : python -B workshop/bench/atlasGHM.py --selftest → ATLAS OK (...)  (live: receipt 199 of 466 kit pieces (43%), 0 workspaces tracked here; a static page with no script)
#62 DESIGN-ONLY apps/desktop/src-tauri/src/tray.rs : the tray already turns red on doctor faults (tray.rs:2). Two blockers: `ghm api status` carries no clinic findings (a ghmGHM.py change, not mine), and this container has no Rust build to test a tray change. Plan: add `clinic` (a finding count) to each status workspace item; WorkspaceView.fault_count adds it.

Checkup: `python -B workshop/bench/checkupGHM.py` → 42 checks, 13 faults. None name a file of mine:
- 10 are map faults: new pieces from other builders that are not in PIECES.md yet, plus win order. They need the integrator's `--map`.
- 2 say `ghm fit` and `ghm prune` have no CONTRACT.md row. ghmGHM.py:991 already wires them; the rows are the integrator's to write.
Every selftest above was re-run after the last edit. A new assertion calls a new function, so it fails without the change.

WIRING:
- CONTRACT.md: rows for `ghm fit <repo> [--json]` and `ghm prune [--days N]`, which ghmGHM.py:991 already routes to fitGHM.py and `retireGHM.py unheard`. Also a surface case for each.
- ghmGHM.py (optional): `ghm ab next|read`, `ghm live`, `ghm replay <transcript> [stack]`, `ghm touch <x>`, `ghm ladder`, `ghm mine` as thin doors to the bench files above (clone only).
- secrets.write (guards owner): add a JWT pattern. `vaccineGHM.py safe --novel` shows the miss. Then re-run with `--log` to start novel.jsonl.
- ATLAS.html: rebuild with `python -B workshop/bench/atlasGHM.py` when the map is rebuilt (the together ring is new). I did not write it.
- A scheduled job (#50): `atlasGHM.py --snapshot <file>`, then publish the file as a private artifact.
- apps/desktop (#62): after `api status` carries clinic counts, add them in monitor.rs WorkspaceView::from_json and fault_count.
- workshop/bench/README.md: rows are already added for fitGHM, minerGHM, touchGHM, ladderGHM, armsGHM, atlasGHM, vaccine --novel/--replay, forecast --curve and retire unheard.
