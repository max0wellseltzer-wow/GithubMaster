# The 21 workflows

A workflow is a flow of blocks whose checks are run by the runner (`flow.py`), not by the one who did the work. It keeps
the log as a hash chain, freezes what judges the work, takes three refusals and then stops, and ends on one card. The kernel is
Max's SLOPprotocols put in code: no claim without its gate; a check is trusted once it has been seen to fail; three tries, then
stop; the evidence stays where it was written.

## Start one

- Say what you want. In a repo with the `works` skill Claude finds the workflow by itself; `works: <words>` or `/works` asks for one outright.
- By hand: `python loadout/skills/flow/flow-blocks/flow.py works` lists them, `pick "<words>"` finds one, `run NAME --goal "..."` starts it.
- From a phone: `phone.html` beside this page writes the job as a link that opens Claude with it filled in (`python works/phone.py --branch NAME --to FILE`).
- In another repo: `python <GithubMaster>/loadout/applyGHM.py <repo> works` puts in the four hooks and the skills (`loadout/stacks/works.txt`).

One result starts the next: a bug `planted-liar` proves starts `red-lock`; a fix `red-lock` locks starts `fix-ferry` when sibling clones
sit beside the repo. At most three links, never the same work twice; `run --alone` turns it off. What a run learns is told to the next one
of its kind (`.claude/flow/lessons.jsonl`).


## Seven for the daily work

**`red-lock`** a bug fixed under a lock. The check is seen red, frozen, and only the code may turn it green.
- Why it was picked: the commonest false done is a check edited until it passes; here the check is frozen by hash and the runner judges.
- Starts on: fix a bug, broken, wrong output or number, crash, exception.
- Leaves: the fix, its check, LOCKED.json and the red and green outputs in the run folder.
- Made from: diagnosing-bugs, tdd, prove-then-fix, already-done, rebuild-detector-quick.
- Real runs: Its lock went up twice on real bugs in GHM's own tools, and it once caught a fix that changed one line more than it needed.
- Verdict: keep: the best of the seven.

**`ask-proof`** every ask of a message done, each with a command that shows it and that failed before the work.
- Why it was picked: a long message loses asks in the middle, and `done` is cheap to say; each ask gets a proof that was red at the start.
- Starts on: a long message with many asks, a list of things to do, do all of these, one by one, finish everything.
- Leaves: PROVEN.md: each ask DONE, BLOCKED or open, with its command.
- Made from: finish-everything, is-it-working, open-steps-sweep, source-labels.
- Real runs: Seven asks about GHM in one message: six done, one held for the owner; its own proof found a kit the author had missed. Again with five asks by a fresh session.
- Verdict: keep.

**`clean-diff`** a branch made fit to review before anyone is asked to.
- Why it was picked: most review rounds go to things code can find; this finds them before the pull request is opened.
- Starts on: clean up before a pull request, PR, review my branch, tidy the diff, ready to push or commit.
- Leaves: the cleaned branch, FINDINGS.json, WAIVED.json and MESSAGE.md ready to paste.
- Made from: staged-secret-scan, silent-failure-hunter, comment-analyzer, deslop, code-review, code-simplifier, block-no-verify-hook, commit-work, changelog-automation.
- Real runs: Three branches. Its first scan of this one was 14 findings, all false, and is mended since. It finds what code can find, and it runs the repo's tests only when given `suite=`; the card says which.
- Verdict: keep, as the last sweep and not as the review.

**`true-tests`** do the tests notice when the code is wrong? Bugs are planted until they do.
- Why it was picked: green tests say nothing about what they would miss; this counts it, then closes it.
- Starts on: are these tests any good, do tests or specs catch mistakes, tests pass but bugs get through, weak tests, coverage means nothing. Needs `target`, `test`.
- Leaves: new tests, and the share of planted bugs caught before and after.
- Made from: flaky-test-verdict, python-testing-patterns, brittle-test-audit, tdd.
- Real runs: 31 of 72 planted bugs caught before, 71 of 72 after, on one GHM module; 119 of 120 on another.
- Verdict: keep.

**`fast-proof`** a slow command made faster, and shown to be, past the noise.
- Why it was picked: `it feels faster` is noise until old and new run turn by turn; a changed answer is caught too.
- Starts on: slow, speed it up, takes too long, takes forever, minutes. Needs `command`.
- Leaves: the change, CLOCK.json, PROFILE.txt and the race's figures.
- Made from: profile-first, python-performance-optimization.
- Real runs: A guard that runs on every shell command: 148 to 57 ms. A gate selftest 22% faster. It also says `slower` when the gain is luck.
- Verdict: keep.

**`lean-start`** the rules page every request pays for, cut without losing a rule.
- Why it was picked: CLAUDE.md is paid for on every request of every session; cutting by eye loses rules, so each one is sealed first.
- Starts on: CLAUDE.md is too long, bloated instructions, rules file, startup context, loaded at startup.
- Leaves: the lighter page, the pages it links, and what each request saves.
- Made from: agent-md-refactor, skill-shelf, token-usage-guide, crafting-effective-readmes.
- Real runs: The flow-blocks page 16.2 to 8.4 KB with every name and order kept. It refuses a page that is lean already.
- Verdict: keep; whether a sentence still means the same needs a reader.

**`safe-handoff`** a handoff that was walked by a machine that knows nothing but what it says.
- Why it was picked: a handoff is believed for days; one false `done` in it costs the next session its first hour.
- Starts on: stop for today, hand this over, handoff, I have to leave, going to bed.
- Leaves: HANDOFF.md, each done line proved in a clean copy, put in the repo's handoff folder.
- Made from: open-steps-sweep, handoff, leave-ready, retro, decision-menu, staged-secret-scan.
- Real runs: Three handoffs, each claim run in a clean copy; one first draft was refused, rightly.
- Verdict: keep.


## Seven that show what you could not see

**`planted-liar`** some of the bugs are lies. How many the reviewer finds says what its silence is worth.
- Why it was picked: `I found nothing` is worth what the finder can find; planting bugs measures that on this very file, and then counts the unfound.
- Starts on: how many bugs or problems are left in this file, go through this file carefully, audit one file, find hidden bugs, can I trust this review. Needs `target`.
- Leaves: the reader's hit rate, proved real bugs, and an estimate of how many remain.
- Made from: code-review, silent-failure-hunter, prove-then-fix, source-labels.
- Real runs: Two real bugs in a trim hook, two more in a memory checker, a real one in a link checker, with the reader's hit rate beside them (5 of 6, 6 of 6).
- Verdict: keep: the best of the seven.

**`cage-match`** the obvious answers are burned first; what gets out has to be both far and true, and a stranger must say so.
- Why it was picked: `be creative` moves nothing; deleting the destination does, and the anchor keeps the escape honest.
- Starts on: ideas nobody would think of, not the obvious or generic answer, original, weird, creative.
- Leaves: ANSWER.md, with its measured distance from the three burned defaults.
- Made from: grill-me, grilling, triangulate, improve-codebase-architecture.
- Real runs: Two questions of this work. Both answers are in use: the phone page opens with the receipt, and a third refusal names whether the check or the work is at fault.
- Verdict: keep, for a question with a well-worn answer.

**`prophecy`** which files will the next commits touch? Sealed first, scored after, against plain habit.
- Why it was picked: a plan is a forecast nobody scores; hiding the real future gives the score today, and back=0 seals a bet on tomorrow.
- Starts on: predict, forecast, guess, what will change next, which files will we touch next week.
- Leaves: SCORE.json: forecast, habit and coin, and the calls that were furthest off.
- Made from: bet-first.
- Real runs: It lost to plain habit three times and won once. That is the honest use of it: it says how little a hunch is worth here.
- Verdict: keep as a toy with a score.

**`resurrection`** a module is buried, and only its written description may bring it back.
- Why it was picked: documentation is never tested; if the module cannot be rebuilt from it, what is missing is exactly what nobody wrote down.
- Starts on: document this module, write docs, only I understand this code, could someone rebuild or rewrite it from the docs, what if this file was lost. Needs `module`, `test`.
- Leaves: WILL.md, proved by a rebuild, and what each round showed was missing.
- Made from: crafting-effective-readmes, comment-analyzer, wait-what.
- Real runs: Two modules came back from words alone. The builder was never a real stranger, so the score flatters the description; it did turn up a crash on one odd byte.
- Verdict: keep, when a description has to stand alone.

**`rule-trial`** every guard hook stands trial: show one thing you refuse.
- Why it was picked: guards pile up and nobody removes one, because nobody knows which still work; a trial shows it in minutes.
- Starts on: are my hooks or guards working, which hooks do nothing, too many hooks, dead hooks, does this guard ever fire or block.
- Leaves: VERDICTS.md: each guard, what it alone holds, and which refuse innocent work.
- Made from: hook-preflight, block-no-verify-hook, lessons-sweep.
- Real runs: Seven guards on trial in ten seconds: four hold alone, two by a witness, one is not installed here. It found a way past the commit gate that no hook closes.
- Verdict: keep: the most useful of the seven.

**`fixed-point`** revise until a round changes nothing that matters, and measure whether it was getting there.
- Why it was picked: `one more pass` never says when to stop; the distance between versions does, and it catches rounds that argue in circles.
- Starts on: polish this document, keep improving or editing until it is done, keep revising the readme, another pass and another, until nothing changes. Needs `file`.
- Leaves: the page, every version of it, and the distances between them.
- Made from: crafting-effective-readmes, source-labels.
- Real runs: Three GHM pages, each with a real gap closed (kits the page never named, limits it never said), stopped by measure and not by mood.
- Verdict: keep.

**`drift-seismograph`** is the work serving the goal, or has the method eaten it? Read off the commits.
- Why it was picked: drift is never decided, it accretes; a picture of the commits shows it, and only the owner can call it deliberate.
- Starts on: am I making progress, going in circles, spinning my wheels, are we drifting, what have we really done.
- Leaves: READING.md, SEISMO.json and a picture of every commit.
- Made from: finish-everything, retro, source-labels.
- Real runs: 400, 200 and 150 commits of GHM: about two thirds on what people install, a third on tooling, no long stretch away from it.
- Verdict: keep, once a month.


## Seven that join repos

**`law-gate`** a repo's unwritten laws, read from its history by Assay and proved to bite before GHM's gate trusts them.
- Why it was picked: GHM's gate checks what someone thought of; Assay finds what nobody wrote down, and the planted break shows the join works.
- Starts on: protect my data files, a file got corrupted or lost rows, what must never change, always been true, guard the records.
- Leaves: GATE.md, for the owner to add to the check list.
- Made from: do-not-reopen-lookup.
- Real runs: Laws from two histories, each broken once to see the check go red; 12 of 12 bite in the last run.
- Verdict: keep, needs an Assay clone.

**`skill-loan`** one skill out of the brain's thousands, borrowed for one job and sent home if it did not help.
- Why it was picked: the brain holds more skills than any session can list; a loan costs nothing on other requests and only stays if it is shown to have helped.
- Starts on: is there a skill for this, borrow a skill from my brain, find the right skill in the library, someone must have made or already written a skill for this, ready made.
- Leaves: the job done, and .claude/skill-loans.json with what stayed and why.
- Made from: librarian, skill-maestro, skill-dupe-check-quick, skill-shelf.
- Real runs: Three loans, one stayed, two went home. Nearly all its worth is the clean return.
- Verdict: keep, small; the weakest of the seven.

**`safe-dock`** another system (Deck, a plugin, a second harness) moves in only after five rehearsals show it takes nothing away.
- Why it was picked: installers read settings that people have edited by hand; one that starts over on a file it cannot read wipes every rule in it.
- Starts on: install deck, a harness or another tool or plugin next to ghm, will their setup or installer overwrite wipe or nuke my hooks and settings, run both together, before I install it. Needs `guest`.
- Leaves: DOCK.md: what the guest does to five kinds of workspace, and a snapshot to go back to.
- Made from: hook-preflight, powershell-windows.
- Real runs: Five rehearsals of another harness moving in: it proved an installer that starts over on a settings file it cannot read, and said so before anything was installed.
- Verdict: keep: run it before any installer.

**`law-compiler`** a protocol in words, tied order by order to the code that holds it.
- Why it was picked: a protocol file asks, GHM's hooks refuse; the map shows which orders are real here and which are hopes.
- Starts on: which rules of my protocol are enforced, or only words, turn this prompt or spec into hooks, is my protocol obeyed, wishful thinking. Needs `protocol`.
- Leaves: LAWS.md: each order, how strongly it is held, and by what.
- Made from: source-labels, do-not-reopen-lookup.
- Real runs: Two protocols: 9 of 23 and 3 of 5 orders held by code, the rest said out loud to be words. It reads numbered orders only.
- Verdict: keep, for a protocol somebody leans on.

**`twin-tide`** the same file in two repos, and one of them moved. Which way does it run?
- Why it was picked: copies between repos drift in silence, and copying the wrong way undoes a fix; git's own history says who is older.
- Starts on: sync two repos, the same file in both repos or projects, copies differ or out of date, which copy is newer, forgot to update the other one. Needs `other`.
- Leaves: TWINS.json and patches for both repos, tried in copies.
- Made from: rebuild-detector-quick, merge-queue.
- Real runs: 43 twins of one pair, and the stale copies of another, with patches tried in copies of both repos.
- Verdict: keep.

**`fix-ferry`** a bug fixed here was often typed in the sibling repos too. Carry the fix over.
- Why it was picked: one fix, many copies of the mistake: the fix commit already holds the search pattern and the cure.
- Starts on: does this bug exist in my other repos, the same mistake elsewhere, apply or port this fix everywhere, check the other projects for it too, sibling repos.
- Leaves: FERRY.md: each fault shown in the sibling, with the fix that exists here.
- Made from: already-done, prove-then-fix, diagnosing-bugs, steward.
- Real runs: Old faults proved in sibling clones, from this repo's own fix commits; most lines it brings are cleared by reading, so budget for that.
- Verdict: keep.

**`fab0-bridge`** any flow here as a fab0 pipeline: started, watched and decided from anywhere.
- Why it was picked: GHM proves a step and forgets the run; fab0 keeps the run and proves nothing; the bridge asks fab0 to hold each gate's own words.
- Starts on: run this workflow in fab0, export to a fab0 pipeline, convert the flow for fab0, track it there. Needs `flow`, `login`.
- Leaves: PIPELINE.yml, which fab0 itself called valid.
- Made from: agentic-actions-auditor.
- Real runs: Every flow exports, and fab0 itself called the exported `red-lock` valid. None has been started there.
- Verdict: keep, needs a fab0 login.


## What was measured, and what was not

- Every workflow has run to its end on a real job, and again after its repairs, except where a line above says otherwise. Two rounds of
  readers tried to cheat them; what got past is now a case in each engine's `--selftest`.
- A fresh Claude on the merged version sped up a gate selftest (6.4 to 3.6 s) and closed 12 of 14 gaps in a check's tests, called from plain words.
- A fresh Claude given only the skill list and a plain request took the right workflow for 20 of 20 jobs, and none for 7 of 7 small asks; with the list cut at 250 letters, as Claude Code shows it, 32 of 33
  (2026-12-24). The words alone (`pick`, no model) put the right one among the first five for 41 of 42.
- Unasked offers (`flow.works`): on 245 real prompts it spoke 6 times, each time to the point.
- `referee` plays a workflow against plain Claude on the same jobs, graded blind. One match was played, `true-tests` on three jobs:
  one win, no loss, two ties, at the same tokens. That is TOO FEW to call. For the other 20, better than plain Claude is UNMEASURED.
- Not judged by any gate: whether a page's sentences still mean the same, whether a reading of the numbers is wise, whether the reader
  or the builder was really a stranger. The cards say so.
- Checks a determined cheat can still get past: a command that prints the right words by a longer road, and a block's own reasons
  (`WAIVE.json`), which are only read for length. The runner stops slips and shortcuts, not malice.

Their blocks, by name: `LIBRARY.md`.
