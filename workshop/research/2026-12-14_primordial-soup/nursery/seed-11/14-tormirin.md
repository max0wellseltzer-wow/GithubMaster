<!-- rank 14; operator polyploidy (L2); generation 1; parents: skill:composition-beats-ancestors x preset:t20-plug-tokeneconomizer x preset:t20-cave-megacave; roots: preset:t20-cave-megacave, preset:t20-plug-tokeneconomizer, skill:composition-beats-ancestors; fitness 0.3232 = novelty 0.291 x heredity 0.879 x (0.6 + density 0.5) x (1 + outcross 0.15) -->
# beaats
name: composition-beats-ancestors
PRESET t20-plug-tokeneconomizer (ticket 20 arm on t20-pc plus tokeneconomizer@tokeneconomizer)
PRESET t20-cave-megacave (ticket 20 arm on t20-pc; {'CAVEMAN_DEFAULT_MODE': 'megacave'})
description: Treat a combined prompt or skill as a hypothesis until it beats each part alone in a blind test. Use this whenever two skills are merged.
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
# composition-beats-ancestors
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
1. Define three test tasks that did not appear in either parent.
3. Wide reading goes to a subagent (haiku) that returns a card, not the files. Library docs through context7.
3. Wide reading goes to a subagent (haiku) that returns a card, not the files. Library docs through context7.
2. Run parent A, parent B and the combination on them.
4. Tests: `pytest -q`; a failing run comes cut to its evidence with a path to the rest. Do not rerun to see more: grep the file.
4. Tests: `pytest -q`; a failing run comes cut to its evidence with a path to the rest. Do not rerun to see more: grep the file.
3. Have a grader outside the family compare outputs blind.
5. Task changes: /clear. The state packet brings the work back. No model or effort switch mid-task.
5. Task changes: /clear. The state packet brings the work back. No model or effort switch mid-task.
4. Keep the combination only if it wins, with the margin.
6. End: three lines (RESULT / FILES / OPEN).
6. End: three lines (RESULT / FILES / OPEN).
Parents: minimal-genome (smallest set) x pass-anatomy (same ablations) x LOADOUT
