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
- `next`: every wish or task answered partly or no ends in one: the command, ticket or pull request that moves it, or `ask
  Max: <question>` when only he can settle it, dropping it included. The selftest refuses one without it.
- A session that maps an ask leaves `verified:` empty. Only Max fills it.
- New asks come from `python -B workshop/build/forge/forgeGHM.py well`. A mapped ask stops showing as unanswered there.
  When `answered` is partly, the gap is what `forgeGHM.py args well:<n>` forges.

## "make sure literally all our work is saved"

- said: workshop/vaults/perm handoffs/2026-11-24_0026_86ff0984_replay-lab-and-the-idle-handoff.md:47; workshop/vaults/perm handoffs/2026-11-30_0438_3d5b78d9_handoff.md:19 (as "make sure we don't lose any of our work")
- kind: wish
- answered: yes
- by: kits/remember/savepoint/savepoint.prompt; kits/remember/shutdown/shutdown.stub+ask; kits/remember/memory/memory.cloud; kits/remember/rescue/rescue.reflog; kits/remember/undo/undo.edit; kits/remember/packet/packet.state
- where: `loadout/kits/remember/memory/memory.cloud/memory_cloud.py::unsaved`; `loadout/kits/remember/savepoint/savepoint.prompt/save_point.py::take`; `loadout/kits/remember/rescue/rescue.reflog/rescue_reflog.py::way_back`; `loadout/kits/remember/undo/undo.edit/undo_edit.py::keep`; `loadout/kits/remember/packet/packet.state/state_packet.py::packet`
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
- answered: yes
- by: map first-whole-preset/20
- mapped: 2026-12-03, a session; closed 2026-12-26: 45 arms and dozens of plugins ran, none beat lean-long, so its last step had nothing to add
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
- gap: threads of a claude.ai project run on the built-in environment, which has no setup script. Seen 2026-12-26 in such a thread: no receipt, no rtk, no graphify, no preset, no trace of a GHM hook. `ghm doctor` now says so and where to pick another.
- next: ask Max: pick "GithubMaster research" under Project settings, Cloud environment, in each project that works on GHM?
- mapped: 2026-12-03, a session; looked at again 2026-12-26
- verified:

## "If their is a way to stop claudes from rebuilds it needs to be part of a githubmaster preset, a stackable, some other kind of modul, or just githubmaster itself"

- said: loadout/practices/README.md:10
- kind: wish
- answered: yes
- by: guards/dupes/dupes.graph; checks/dupes/dupes.clones; checks/rebuild/rebuild.island; checks/rebuild/rebuild.judge; guards/rebuild/rebuild.notice; recipe find-before-build
- where: `loadout/guards/dupes/dupes.graph/dupes_guard.py::before_write`; `loadout/checks/dupes/dupes.clones/dupes_check.py::check`; `loadout/checks/rebuild/rebuild.island/island_check.py::islands`; `loadout/checks/rebuild/rebuild.judge/judge_check.py::review`; `loadout/guards/rebuild/rebuild.notice/rebuild_notice.py::hold`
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
- by: preset spark-long; preset sure-quality; file workshop/bench/crownGHM.py
- where: `workshop/bench/crownGHM.py::tripled`
- gap: measured since 2026-12-26 as a third of bare's failures at bare's cost or less. spark-long, the default: met on headroom (fails 0% against 32%, cost 0.29x) and recall, neither surely yet; not on long-cloud (17% against 15%) or SWE-bench (50% against 50%).
- next: `python -B workshop/bench/crownGHM.py tripled spark-long` names the runs still to buy; long-cloud is the panel to win
- mapped: 2026-12-03, a session; looked at again 2026-12-26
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

## "NEVER claim to be locked out when you are just being lazy."

- said: workshop/vaults/perm handoffs/2026-12-16_1512_eadd3d15_handoff.md:159
- kind: wish
- answered: yes
- by: checks/claims/claims.blocked
- where: `loadout/checks/claims/claims.blocked/claims_blocked.py::claims`; `loadout/checks/claims/claims.blocked/claims_blocked.py::refusals`
- mapped: 2026-12-26, a session. In stack safe; the default preset leaves out checks that send a session back, so it is not on everywhere
- verified:

## "can we just give claude.md everything it needs and then prevent it from getting edited? I work with a lot of claude sessions and almost all of them really want to slop up that claude md file badly. They always try and add something that sessions absolutely do not need to be reading every single time. Edit the nonsense claude.md has grown into and return it to its former glory /grill-me"

- said: workshop/vaults/perm handoffs/2026-12-16_1512_eadd3d15_handoff.md:127
- kind: wish
- answered: yes
- by: file loadout/guards/layout/guard.py; file .github/workflows/ci.yml; guards/rules/rules.base
- where: `loadout/guards/layout/guard.py::protected`
- mapped: 2026-12-26, a session
- verified:

## "some sessions need to load web search in at the start some do not."

- said: workshop/vaults/perm handoffs/2026-12-17_2129_885e6e4b_handoff.md:123
- kind: wish
- answered: yes
- by: file config/cues.txt; kits/remember/capsule/capsule.cue; file config/tools-kept.txt
- mapped: 2026-12-26, a session. A prompt that asks for the web is told to load the web tools; any other pays nothing
- verified:

## "what does the free version of claude offer? not claude code right? well I need to know what from GHM we can use on a free account for full usage saving effects"

- said: workshop/vaults/perm handoffs/2026-12-17_2129_885e6e4b_handoff.md:92
- kind: question
- answered: n/a
- by: file apps/free-plugin/README.md
- mapped: 2026-12-26, a session
- verified:

## "include all connectors, plugins, impliments, claude /skills and literally everything we might need to install that free account users can make use of"

- said: workshop/vaults/perm handoffs/2026-12-17_2129_885e6e4b_handoff.md:94
- kind: wish
- answered: partly
- by: file apps/free-plugin
- gap: GHM Jr 3.3 is built and benched headless; nobody has run it in the claude.ai app on a free account.
- next: ask Max: 15 minutes on a free account with `apps/free-plugin/REAL-APP-TEST.md`? No bench can open the claude.ai app.
- mapped: 2026-12-26, a session
- verified:

## "you need to use your full fascination, motivation and inspiration to perfect this plugin"

- said: workshop/vaults/perm handoffs/2026-12-17_2129_885e6e4b_handoff.md:350
- kind: task
- answered: partly
- by: file apps/free-plugin
- gap: GHM Jr 3.3 is built and benched headless; nobody has run it in the claude.ai app on a free account.
- next: ask Max: 15 minutes on a free account with `apps/free-plugin/REAL-APP-TEST.md`? No bench can open the claude.ai app.
- mapped: 2026-12-26, a session
- verified:

## "make sure it uses all attributes from the other plugins that increase quality and are still relevant and a quality boost for free accounts"

- said: workshop/vaults/perm handoffs/2026-12-17_2129_885e6e4b_handoff.md:354
- kind: task
- answered: partly
- by: file apps/free-plugin/shelf; file apps/free-plugin
- gap: GHM Jr 3.3 is built and benched headless; nobody has run it in the claude.ai app on a free account.
- next: ask Max: 15 minutes on a free account with `apps/free-plugin/REAL-APP-TEST.md`? No bench can open the claude.ai app.
- mapped: 2026-12-26, a session
- verified:

## "lets make full use of all GHM resources to improve GHM jr by the maximum amounts possible, fascinating to you."

- said: workshop/vaults/perm handoffs/2026-12-17_2129_885e6e4b_handoff.md:376
- kind: task
- answered: partly
- by: file apps/free-plugin
- gap: GHM Jr 3.3 is built and benched headless; nobody has run it in the claude.ai app on a free account.
- next: ask Max: 15 minutes on a free account with `apps/free-plugin/REAL-APP-TEST.md`? No bench can open the claude.ai app.
- mapped: 2026-12-26, a session
- verified:

## "Make sure ghm jr plugin is worth the startup context it takes to run it."

- said: handoffs/2026-12-23_2130_jr33_handoff.md:23
- kind: wish
- answered: yes
- by: file apps/free-plugin
- mapped: 2026-12-26, a session, from that note's figures: it loads only in a chat that starts with ghm; one ordinary question cost $0.048 with it and without
- verified:

## "lets remove the limit completely OR make it 99.5 percent"

- said: workshop/vaults/perm handoffs/2026-12-18_0549_85afbf12_handoff.md:132
- kind: wish
- answered: yes
- by: file workshop/bench/benchGHM.py
- mapped: 2026-12-26, a session. PLAN_STOP is 0.995
- verified:

## "context /data system I should say, not all data has to be used as context after all"

- said: workshop/vaults/perm handoffs/2026-12-18_2213_27eb864b_handoff.md:23
- kind: wish
- answered: yes
- by: kits/remember/keel/keel.os; preset keel
- where: `loadout/kits/remember/keel/keel.os/keel.py::selftest`
- mapped: 2026-12-26, a session
- verified:

## "rtk needs to be on goofy"

- said: workshop/vaults/perm handoffs/2026-12-19_0835_102cd897_handoff.md:99
- kind: wish
- answered: partly
- by: kits/shrink/rtk/rtk.base
- gap: on where the cloud setup ran or on a PC; absent in project threads on the built-in environment. Outside GithubMaster the default preset leaves it out (-5% to +1% in 1,740 runs).
- next: settled 2027-01-01 (Max: judge what is not worth it): rtk stays on here and out of the default preset, because it measured level. Reopen on a bench that shows a gain.
- mapped: 2026-12-26, a session
- verified:

## "maybe we should create a meta piece? also I call pieces domains. please remember that"

- said: workshop/vaults/perm handoffs/2026-12-18_1143_8ec86eb4_handoff.md:114
- kind: wish
- answered: yes
- by: file memory/glossary/2026/2026-12-18_0933_ghm-s-domains-about-11.md; file workshop/build/breedGHM.py
- mapped: 2026-12-26, a session
- verified:

## "maybe we should use this sesh as a model to build flow blocks that crosspollinate and crossbreed AND make use of the results of that process to build vague and specific and interesting and fascinating things."

- said: workshop/vaults/perm handoffs/2026-12-18_1143_8ec86eb4_handoff.md:125
- kind: wish
- answered: yes
- by: recipe breed-to-build; file workshop/build/breedGHM.py
- mapped: 2026-12-26, a session
- verified:

## "I want to find the best preset or stackable combo to always load into claude code sessions. Then I want to build a new one from what we found by breeding mutating, hybridizing and brainstorming new stackables that will be far superior in quality and in savings"

- said: workshop/vaults/perm handoffs/2026-12-18_1143_8ec86eb4_handoff.md:24
- kind: wish
- answered: partly
- by: file workshop/bench/crownGHM.py; file workshop/bench/soupGHM.py; preset spark-long
- where: `workshop/bench/crownGHM.py::verdict`
- gap: the bar exists and presets were bred, but no preset is crowned: the default holds the place by word.
- next: `python -B workshop/bench/crownGHM.py missing spark-long` lists the runs that would decide it
- mapped: 2026-12-26, a session
- verified:

## "make sure GHM is using the best things it can for its defaults"

- said: handoffs/2026-12-18_0930_276c7ae1_handoff.md:20
- kind: wish
- answered: partly
- by: file workshop/bench/crownGHM.py; preset spark-long
- where: `workshop/bench/crownGHM.py::verdict`
- gap: the same gap: no default is crowned yet.
- next: `python -B workshop/bench/crownGHM.py missing spark-long`
- mapped: 2026-12-26, a session
- verified:

## "if its a cost and not a savings then it needs to go asap"

- said: handoffs/2026-12-18_0930_276c7ae1_handoff.md:21
- kind: ruling
- answered: n/a
- by: file workshop/bench/retireGHM.py
- mapped: 2026-12-26, a session
- verified:

## "Keep building things until you have built 55 objectively useful things that literally improve GHM by noticeable or measurable amounts. Any amount that is measurable will do."

- said: handoffs/2026-12-18_0930_276c7ae1_handoff.md:16
- kind: task
- answered: partly
- by: file workshop/research/2026-12-18_burst-control/LEDGER.md
- gap: its last row is number 24 of 55; nothing was added since 2026-12-19.
- next: count dropped 2027-01-01 (Max: judge what is not worth it). Later waves log what they measured in `workshop/bench` and their own research folders; 55 in one ledger proves nothing more.
- mapped: 2026-12-26, a session
- verified:

## "save and implement the useful discoveries you made into claude or GHM as well do not forget to always do that"

- said: handoffs/2026-12-18_0930_276c7ae1_handoff.md:19
- kind: ruling
- answered: n/a
- by: kits/remember/memory/memory.base
- mapped: 2026-12-26, a session
- verified:

## "Things we might think we NEED claude to do completely but claude only needs to do partially or barely at all."

- said: handoffs/2026-12-13_1219_47f50522_handoff.md:20
- kind: wish
- answered: yes
- by: kits/reflex/route/route.hands; file loadout/kits/hookkit.py; recipe distill-source
- where: `loadout/kits/hookkit.py::ask`
- mapped: 2026-12-26, a session; looked at again 2027-01-01: route.hands merged (pull request 587), on call, not in the default preset
- verified:

## "That's one thing I notice you never go longer or shorter when you need to even when you desperately need to. Its a major weakness I don't think LLMs have come even close to solving on a per token basis."

- said: workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md:61
- kind: wish
- answered: partly
- by: kits/shrink/caveman/caveman.core; kits/guide/guide/guide.steps
- gap: replies go shorter, and fuller for "how do I"; nothing makes one longer because the question needs it, and nothing measures a wrong length.
- next: dropped 2027-01-01 (Max: judge what is not worth it). A length nudge with no bench behind it would be a guess; if it comes back, bench first: questions whose right length differs, graded on facts given and words spent.
- mapped: 2026-12-26, a session
- verified:

## "i want to create hooks that have and allow us to exert full mastery and full control and full modularity of every part of a claudes context"

- said: workshop/vaults/perm handoffs/2026-12-18_1043_4e349e2d_handoff.md:21
- kind: wish
- answered: yes
- by: kits/limit/switchboard/switchboard.base
- where: `loadout/kits/limit/switchboard/switchboard.base/switchboard.py::dispatch`
- mapped: 2026-12-26, a session
- verified:

## "(when I am about to lose my cach for being idle I want you to write a handoff document in a place where they go."

- said: workshop/vaults/perm handoffs/2026-11-24_0026_86ff0984_replay-lab-and-the-idle-handoff.md:49
- kind: wish
- answered: yes
- by: kits/limit/cache/cache.handoff
- where: `loadout/kits/limit/cache/cache.handoff/idle_handoff.py::start`
- mapped: 2026-12-26, a session
- verified:

## "I want to increase the quality of our default work flow in githubmaster."

- said: workshop/vaults/perm handoffs/2026-11-30_0328_66faf068_handoff.md:18
- kind: wish
- answered: partly
- by: preset spark-long; file workshop/bench/crownGHM.py
- gap: the "tripled" ask above, first half: better than bare on two panels of the four with enough runs.
- next: `python -B workshop/bench/crownGHM.py tripled spark-long`
- mapped: 2026-12-26, a session
- verified:

## "bring this session to a close after we have done everything and you have read the session to make sure you missed no options. I do believe though we have merge conflicts to deal with first before we can even begin the closing chapter."

- said: workshop/vaults/perm handoffs/2026-11-30_0328_66faf068_handoff.md:33
- kind: task
- answered: n/a
- by: skill open-steps-sweep
- mapped: 2026-12-26, a session
- verified:

## "I need the best preset for long context intensive multisession projects and multi project sessions"

- said: loadout/presets/use/lean-bone.json:4
- kind: wish
- answered: yes
- by: preset lean-bone; file loadout/skills/setup/preset-picker/preset-picker.base/SKILL.md
- mapped: 2026-12-26, a session. Raced and chosen 2026-12-06; the preset's own page and the picker did not say so until now
- verified:

## "I want to create a single orchestrating controlling truly agentic Claude Code instance to mastermind"

- said: workshop/vaults/must-do/deck-admin-agent.md:3
- kind: wish
- answered: no
- by: preset lean-bone
- gap: Deck's admin agent (build mode, and run mode on lean-bone) belongs in the deck repo; nothing here can finish it.
- next: closed here 2027-01-01 (Max: judge what is not worth it). It is deck work; `workshop/vaults/must-do/deck-admin-agent.md` holds the spec for a session on that repo.
- mapped: 2026-12-26, a session
- verified:
