# What Max asked for, and what answers it

The demand map, beside `PIECES.md` (the supply map). Every piece says what it *does*. This page says what Max
*asked for*, in his exact words, and which pieces, presets, recipes or tickets answer each ask.
Why it exists: the card index and the graph are built from what code does, so a search in Max's own words found
none of the pieces that answer them (2026-12-03: 0 of 5 of his quoted wishes reached their piece). Each heading below
is his words, so `fractal.py find "<his words>"` lands here, and the line under it names the answer.

Rules:
- A heading is Max's words, quoted exactly. It is never reworded.
- `said` gives the file:line where he said it. `lookGHM.py --selftest` fails if the words are not there.
- `kind`:
  - wish: a standing need a piece can answer.
  - ruling: a way of working; it lives in `loadout/practices/`.
  - task: one session's job.
  - question: something he asked, not something he wants.
- `answered`: yes, partly (then `gap` says what is missing), no or n/a. `by` names things that exist; the selftest checks each one.
- `where`: the functions that do the answering, as `file.py::function`. graphify reads each as an edge from the
  ask's heading, so `graphify affected "<file.py::function>"` names the asks a change touches. Code only: graphify ties a
  markdown link to the whole page, not to one ask, so a recipe, map or preset answer stays in `by` alone.
- A session that maps an ask leaves `verified:` empty. Only Max fills it.
- New asks come from `python -B workshop/build/forge/forgeGHM.py well`. A mapped ask stops showing as unanswered there.
  When `answered` is partly, the gap is what `forgeGHM.py args well:<n>` forges.

## "make sure literally all our work is saved"

- said: workshop/vaults/perm handoffs/2026-11-24_0026_86ff0984_replay-lab-and-the-idle-handoff.md:47; workshop/vaults/perm handoffs/2026-11-30_0438_3d5b78d9_handoff.md:19 (as "make sure we don't lose any of our work")
- kind: wish
- answered: partly
- by: kits/remember/savepoint/savepoint.prompt; kits/remember/shutdown/shutdown.stub+ask; kits/remember/memory/memory.cloud; kits/remember/rescue/rescue.reflog; kits/remember/undo/undo.edit; kits/remember/packet/packet.state
- where: `loadout/kits/remember/memory/memory.cloud/memory_cloud.py::unsaved`; `loadout/kits/remember/savepoint/savepoint.prompt/save_point.py::take`; `loadout/kits/remember/rescue/rescue.reflog/rescue_reflog.py::way_back`; `loadout/kits/remember/undo/undo.edit/undo_edit.py::keep`; `loadout/kits/remember/packet/packet.state/state_packet.py::packet`
- gap: memory.cloud says at Stop which memory notes are not committed or not pushed. Nothing says the same for all other work: commits and worktree branches not pushed, which a cloud container loses when it is reclaimed.
- mapped: 2026-12-03, a session, from each piece's PIECES.md line and a grep for "unpushed" in loadout/
- verified:

## "I wish you wouldn't bother me with the bad reasoning I have specifically asked you not to force upon me."

- said: loadout/practices/README.md:15
- kind: ruling
- answered: n/a
- by: file loadout/practices/README.md
- mapped: 2026-12-03, a session
- verified:

## "Literally all of them need to be tested for longer session-project-contexts All of them and a few more"

- said: workshop/vaults/wayfinder/first-whole-preset/20-skills-on-long-sessions.md:11
- kind: task
- answered: partly
- by: map first-whole-preset/20
- gap: the ticket is open: screening and finals are done; step 6 waits on Max.
- mapped: 2026-12-03, a session, from the ticket's status line
- verified:

## "longer and cheaper is for sure the first build I want to make with you. Its the one I will use the most."

- said: workshop/vaults/perm handoffs/2026-11-23_2132_b0fd42c5_one-place-lean-long.md:59
- kind: wish
- answered: yes
- by: preset lean-long; preset sure-quality
- mapped: 2026-12-03, a session. sure-quality replaced lean-long as the default on 2026-11-29, in Max's words
- verified:

## "I need the /handoff to contain all the contestants we have right now"

- said: workshop/vaults/perm handoffs/2026-11-24_0845_012R3Cnc_contestants-brief-and-open.md:3
- kind: task
- answered: yes
- by: recipe contest; kits/limit/cache/cache.handoff
- mapped: 2026-12-03, a session
- verified:

## "make sure you find a winner to the contest at some point."

- said: workshop/vaults/perm handoffs/2026-11-24_0845_012R3Cnc_contestants-brief-and-open.md:109
- kind: task
- answered: n/a
- by: recipe contest
- mapped: 2026-12-03, a session
- verified:

## "make sure we are using the ultimate savings stack from githubmaster"

- said: workshop/vaults/perm handoffs/2026-11-24_0959_30078c92_handoff.md:24
- kind: task
- answered: n/a
- by: preset sure-quality
- mapped: 2026-12-03, a session
- verified:

## "If it works live is literally the only thing I need to know."

- said: workshop/vaults/perm handoffs/2026-11-24_0959_30078c92_handoff.md:99
- kind: ruling
- answered: n/a
- by: checks/claims/claims.tests
- where: `loadout/checks/claims/claims.tests/claims_tests.py::scan`
- mapped: 2026-12-03, a session. claims.tests is the nearest: "tests pass" is not said without a run
- verified:

## "should we add any of these skills to one of our constant workflows made and operated by a stackable?"

- said: workshop/vaults/wayfinder/first-whole-preset/20-skills-on-long-sessions.md:9
- kind: question
- answered: n/a
- by: map first-whole-preset/20
- mapped: 2026-12-03, a session
- verified:

## "should be like my PC or better then my PC"

- said: workshop/vaults/perm handoffs/2026-11-25_0221_012R3Cnc_skills-and-plugins-on-long-sessions.md:25
- kind: wish
- answered: partly
- by: file loadout/cloudGHM.py; file cloud-environment
- where: `loadout/cloudGHM.py::steps`; `loadout/cloudGHM.py::run`; `loadout/doctorGHM.py::cloud_fault`
- gap: on 2026-12-03 doctorGHM reported that the cloud setup failed a step ("preset sure-quality --local") in this container. Run by hand on 2026-12-04 it works; its error was lost. The receipt keeps the error since then.
- mapped: 2026-12-03, a session
- verified:

## "If their is a way to stop claudes from rebuilds it needs to be part of a githubmaster preset, a stackable, some other kind of modul, or just githubmaster itself"

- said: loadout/practices/README.md:10
- kind: wish
- answered: yes
- by: guards/dupes/dupes.graph; checks/dupes/dupes.clones; checks/rebuild/rebuild.island; checks/rebuild/rebuild.judge; guards/rebuild/rebuild.notice; recipe find-before-build
- where: `loadout/guards/dupes/dupes.graph/dupes_guard.py::before_write`; `loadout/checks/dupes/dupes.clones/dupes_check.py::check`; `loadout/checks/rebuild/rebuild.island/island_check.py::islands`; `loadout/checks/rebuild/rebuild.judge/judge_check.py::check`; `loadout/guards/rebuild/rebuild.notice/rebuild_notice.py::hold`
- mapped: 2026-12-03, a session. The same search failed in Max's words before this page existed, the root cause these guards only catch after the fact
- verified:

## "I need all my best token saving /skills to be made into awesome, presets, maps, and stackables/stacks for githubmaster."

- said: workshop/vaults/perm handoffs/2026-11-24_0611_012R3Cnc_cloud-wide-task-languages-contest.md:53
- kind: wish
- answered: yes
- by: preset lean-lang
- mapped: 2026-12-03, a session. lean-lang's own `for` quotes these words
- verified:

## "I want the quality of responses to be tripled well keeping usage where it is at or lower."

- said: workshop/vaults/perm handoffs/2026-11-30_0328_66faf068_handoff.md:105
- kind: wish
- answered: partly
- by: preset sure-quality
- gap: sure-quality's `measured` holds costs and one quality count (0 invented answers in 36). Nothing measures "tripled".
- mapped: 2026-12-03, a session
- verified:

## "yes measure why not. I want all the waves (all 40+) created"

- said: workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md:21
- kind: task
- answered: yes
- by: file workshop/bench/speed-waves.md
- mapped: 2026-12-04, a session. speed-waves.md has 43 numbered rows
- verified:

## "compaction is not worth the quality trade of in my experience, we need maximum quality."

- said: workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md:54
- kind: ruling
- answered: n/a
- by: file loadout/practices/README.md
- mapped: 2026-12-04, a session
- verified:

## "I don't have a turn that round you should have just cut the text."

- said: workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md:60
- kind: ruling
- answered: n/a
- by: file loadout/practices/README.md
- mapped: 2026-12-04, a session. Said of a "my turn" section left in a reply with nothing for him to do
- verified:

## "you don't need to measure the cost of tests. tests are quality only around here. They are the most important tool in our toolcase by 2 times."

- said: workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md:65
- kind: ruling
- answered: n/a
- by: file loadout/practices/README.md
- mapped: 2026-12-04, a session
- verified:
