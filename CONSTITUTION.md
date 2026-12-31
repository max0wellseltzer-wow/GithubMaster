# The GithubMaster constitution

What this repo holds true, written down once, each article with the code that makes it true.

GithubMaster was not designed from these articles. They were read out of it: out of the guards, checks and bench
that exist, the incidents that made them, and Max's corrections. Writing them down does one new thing. Every article
names what holds it, the checkup reads those names (`workshop/bench/checkupGHM.py`, the `constitution` check), and
a holder that is renamed, moved or deleted is a fault the next time the doctor runs. A principle cannot quietly stop
being enforced. And an article that nothing holds has to say so.

This page is for people and for the checkup. It is not loaded into sessions: a session pays for every token it
carries (article 11), and the articles already reach sessions through the hooks and rules that hold them.

## How an article is held

Each holder is one line: how strongly it holds, the file, the name in that file, and what it does. From strongest:

| Strength | Means | The checkup verifies |
|---|---|---|
| refused | a hook stops the act in the session, at the moment it is tried | the file is there and defines the name |
| built | the only code path that does the thing does it this way | the file is there and defines the name |
| checked | a check, selftest or bench run fails afterwards when it is broken | the file is there and defines the name |
| told | a rule in text tells the model; the model can still disobey | the file is there and holds the words |
| promised | nothing holds it yet: the article is an intention, said plainly | nothing; it is counted |

An article is as strong as its strongest holder. The tally below is checked against the articles, so this page
cannot claim more enforcement than it has.

Tally: 26 articles. 8 refused, 11 built, 7 checked, 0 told, 0 promised. 7 promises inside held articles.

## The articles

### 0. This constitution holds itself.

An article whose holder disappeared is a broken law that still reads as one. So the page is checked like code: every
holder named here must still exist, every article must name one (or say "promised"), and the tally must be true.

- checked `workshop/bench/checkupGHM.py` `constitution`: reads this page; a missing holder, an unheld article or a wrong tally is a fault.
- checked `workshop/bench/heardGHM.py` `heard_articles`: a holder that is defined but does nothing (a hook no settings, preset or stack wires; a name nobody calls; a check nothing runs) is read as words, and the articles so held are listed (`heardGHM.py articles`).

### 1. Claim only what you checked.

Done, passing, fixed, created: a word that reports a fact is said only after the fact was looked at, in this turn.
A cheap claim costs Max a wrong decision later, which is the dearest token there is.

- refused `loadout/checks/claims/claims.tests/claims_tests.py` `reply`: a session that says its tests pass, with no test run since its last edit, is sent back.
- refused `loadout/checks/claims/claims.files/claims_files.py` `missing`: a session that says it made a file that is not there is sent back.
- refused `loadout/checks/claims/claims.answers/claims_answers.py` `unanswered`: a question Max asked that no reply touched is sent back.
- told `.claude/preset.md` `Claim only what a line you read or a command you ran shows`: the workspace's preset step 7.
- checked `workshop/bench/checkupGHM.py` `faults`: a check that cannot run is itself a fault, never a silent pass.

### 2. Pieces add; they never take away.

A piece adds one thing to a workspace and leaves what was there. That is what lets any set of pieces stack in any
order, in a repo nobody here has seen.

- built `loadout/settings_merge.py` `merge`: the one way a piece writes shared settings; it adds hooks and rules and removes none.
- built `loadout/mirrorGHM.py` `unapply`: taking a piece out is its own command, shown as a plan first, never a side effect.

### 3. Nothing is trusted until it is proved to stack.

A piece that works alone proves nothing about the workspace it lands in. Every pair and every stack is installed and
run before it is called working.

- checked `workshop/bench/benchGHM.py` `grid`: every pair of pieces is installed together and asked the same things.
- checked `workshop/bench/checkupGHM.py` `proof`: STACKS.md proves every stack file, and nothing in it failed.

### 4. A cheap wrong answer is a loss, never a saving.

The bench prices an arm by what it costs per RIGHT answer, not per run. A preset that halves the bill and halves the
right answers saved nothing.

- built `workshop/bench/armsGHM.py` `table`: an arm is a winner only if every run of it was RIGHT.
- built `workshop/bench/nextGHM.py` `prices`: an arm's price is its cost over its chance of RIGHT, drawn from the rows.
- checked `workshop/bench/nextGHM.py` `selftest`: an arm at half bare's cost that is RIGHT one time in four must lose to bare.

### 5. A change is a bet, written before it is made, and the evidence settles it.

What failed, why, the fix, which questions it should fix and which it risks: written and locked before the edit.
The next bench run calls it EFFECTIVE, PARTLY, MIXED, HARMFUL or NO EFFECT, and says keep or roll back.

- built `workshop/bench/evolveGHM.py` `make_bet`: a bet without its failure, cause, fix, fixes and risks is refused, and it is hashed when written.
- built `workshop/bench/evolveGHM.py` `judge`: the settlement compares the rows before and after, question by question.
- promised: rolling back a HARMFUL change is printed as a git command, never run; Max runs it.

### 6. Noise is not signal.

A question that came out RIGHT and WRONG under the same pieces is noise, and no bet may rest on it. Many savings
judged at once are judged together, so a lucky one does not pass as a finding.

- built `workshop/bench/evolveGHM.py` `score`: a question graded both ways under one version is "unstable".
- built `workshop/bench/benchGHM.py` `dealt_chance`: an exact test by relabelling, which assumes nothing about the noise.
- checked `workshop/bench/benchGHM.py` `odds`: savings are called by Benjamini and Hochberg's rule, about one in ten called is expected wrong, and the page says so.

### 7. A fix shaped to the test is not a fix.

A piece that names the question it was bet to fix has learned the exam, not the work.

- checked `workshop/bench/evolveGHM.py` `names_the_answer`: the settlement lists every file of the piece that names a question it was bet to fix.

### 8. Evidence expires when the thing it measured changes.

A row is about the pieces as they were when it was written. When a piece changes, its rows become history, and a
verdict that rests on them is a verdict about a piece that is gone.

- built `workshop/bench/benchGHM.py` `pieces_sha`: every row carries one hash of the code of every piece in its arm.
- checked `workshop/bench/nextGHM.py` `judge`: an arm whose pieces changed since its rows is marked, and a leader so marked is refreshed first, even on a settled sheet.
- checked `workshop/bench/stampGHM.py` `stamp_check`: a research page's `pieces_sha:` stamp is compared with the preset's pieces now (CURRENT, STALE or UNKNOWN); a page that prints a verdict table and has no stamp is listed.
- promised: a verdict page must carry the stamp; of the 13 pages that print a verdict table on 2026-12-31 4 have one, and an unstamped page is counted, not failed.

### 9. The bench spends where knowing is cheapest.

Bench money buys knowledge. A run is worth the risk it removes from a decision, divided by what it costs. A sheet
whose leader is certain buys nothing more until a piece changes.

- built `workshop/bench/nextGHM.py` `worth`: the expected loss one more run would remove, from imagined runs drawn from the rows.
- checked `workshop/bench/nextGHM.py` `selftest`: a settled sheet buys nothing, and a hopeless arm is worth the least.

### 10. Nothing is built twice.

A second copy of something the repo has splits every future fix in two. Before a file is written, what already
exists is asked.

- refused `loadout/guards/dupes/dupes.graph/dupes_guard.py` `allowed`: a second copy is refused before it is written; only Max's list lets one through.
- checked `workshop/bench/checkupGHM.py` `one_name`: no two hook files share a name.

### 11. Every token is rent.

What a session carries, it pays for on every turn. Output is shortened, cards are read before files, and the cost of
a piece is measured, not guessed.

- built `loadout/kits/shrink/trim/trim.pointer/trim_pointer.py` `shorten`: a command's long output goes to a file; the session gets its head, its tail and the path.
- checked `workshop/bench/benchGHM.py` `rent`: what each piece costs or saves, per question, against the same preset without it.
- built `loadout/chainGHM.py` `start`: a button run at session start prints nothing when all is ok, and at most a few lines per step otherwise.
- checked `workshop/bench/retireGHM.py` `retire_report`: every piece the bench's `rent` calls COSTS is reported, and the one its `odds` (all questions as one test) also calls COSTS gets the preset and stack lines that would take it out, and whether the rows still describe the pieces as they are.
- promised: taking a costing piece out is still Max's decision (article 12): the lines are printed, never run.

### 12. What cannot be taken back is asked first.

A push to main, a secret written to disk, a file outside the layout: these are refused or asked, not undone.

- refused `loadout/guards/mainpush/mainpush.refuse/mainpush_refuse.py` `reply`: a push that targets main or master is refused.
- refused `loadout/guards/secrets/secrets.write/secrets_write.py` `reply`: a write that holds a secret is refused.
- built `loadout/chainGHM.py` `check`: a button's step is a ghm command from a fixed list and nothing else, at save, in a file edited by hand, and at run.
- built `loadout/chainGHM.py` `set_trigger`: a button that changes things cannot be made to run by itself at session start.

### 13. One folder, one writer.

On 2026-11-17 two sessions writing in one folder overwrote each other. Since then no session edits GithubMaster's
main folder; each works in its own worktree and merges.

- refused `loadout/guards/layout/guard.py` `guard_edit`: an edit in the main folder is refused, with the worktree command to use instead.

### 14. A loop is stopped, not watched.

A session that puts a file back into bytes it already held, or runs a command that failed the same way three times,
is going round in a circle. It is stopped while the circle is small.

- refused `loadout/guards/loop/loop.cycle/loop_cycle.py` `reply`: a third return of a file to bytes it held is refused.
- refused `loadout/guards/breaker/breaker.trip/breaker_trip.py` `reply`: a command that failed the same way three times is refused until something changes.

### 15. Every real mistake becomes a test.

A mistake a session made once is typed into a real session again, on every bench run, until it cannot happen.

- checked `workshop/bench/benchGHM.py` `incidents`: every line of incidents.txt is replayed; exit 1 while any is open.
- checked `workshop/bench/checkupGHM.py` `incidents`: the doctor faults an incident that was not replayed or is open.

### 16. Max's own words outrank the tools' rules; the newest correction wins.

The pieces serve the person using them. When a rule of a piece and what Max said pull apart, Max wins, and a
correction replaces what it corrects.

- told `apps/caveman-plugin/skills/caveman/SKILL.md` `Max's own words`: the order of who wins, second only to safety and truth.
- told `.claude/preset.md` `Newest correction wins`: the workspace's preset step 9.
- checked `workshop/bench/heardGHM.py` `heard_report`: each row of `loadout/practices/README.md` has a line in `holders.txt` naming the file and name that hold it, or `none`; a renamed or deleted holder is a fault.
- promised: 6 of the 13 practice rows are words only (`none`, 2026-12-31): no code holds them yet; and the links are a session's reading, not yet read by Max.

### 17. GithubMaster is judged from outside.

The inside is too big to read whole, so nobody has to: `CONTRACT.md` says what every `ghm` command takes, prints and
writes, and sessions that only use GithubMaster read that page instead of the code. The inside may be rewritten
freely while the outside holds. (Max, 2026-12-05: "githubmaster is becoming a gordian-knot-blackbox; use that to our
advantage".)

- checked `workshop/bench/surfaceGHM.py` `sweep`: each pinned `ghm` command runs in a throwaway sandbox and must print its saved snapshot, exit code included.
- checked `workshop/bench/checkupGHM.py` `contract`: a `ghm` command with no row in CONTRACT.md, a case named in no row, a case with no snapshot or a snapshot with no case is a fault.
- told `CLAUDE.md` `USING GHM (not changing it)`: a session using GHM, not changing it, reads that page and not `loadout/` or `workshop/`.

### 18. Use the folder that is there.

Nothing gets a new folder, command, setting or dependency until the ones that exist were looked at, and complexity is added only where it cannot be
avoided. A folder that fits well enough is the right one. (Max, 2026-12-26: "You do not get to make new folders before
checking if a fitting enough folder already exists, that needs to be a hook or locked into GHM as a principal".)

- refused `loadout/guards/dupes/dupes.graph/dupes_guard.py` `ask_folder`: a new folder, by a write or by mkdir, is refused once with the existing folders that fit it best; only sent again is it made.
- refused `loadout/guards/dupes/dupes.graph/dupes_guard.py` `ask_names`: so is a new command or environment variable that shares a telling word with one that exists.
- refused `loadout/guards/dupes/dupes.graph/dupes_guard.py` `ask_packages`: so is a package no manifest listed.
- promised: that the session looked inside them before it sent it again is its word; no code reads that.

### 19. No piece is born without a moment.

A good piece that nothing wakes helps nobody: of the 282 pieces a smaller copy cut, 154 worked or wanted only a repair, and each
had waited for someone to know its name. So a new piece says what wakes it, code checks that it does, and what counts as use is a
wake that Claude acted on, not a mention. (Max, 2026-12-26: "all seven need to get used automatically or semi automatically at key points".)

- built `workshop/build/makeGHM.py` `birth_row`: a piece is not made until it is said when it wakes.
- checked `workshop/bench/wakesGHM.py` `check`: in the commit gate (moments.base's selftest) and the checkup, a new piece nothing wakes, or an old one that lost its moment, is a fault.
- checked `workshop/bench/wakesGHM.py` `prove`: a new row's own example is played in a fresh install; silence there, or an answer to ordinary work, is a fault.
- built `loadout/kits/ears.py` `settle`: what Claude did after a piece spoke is counted on this computer, and the checkup and `ghm prune` read that count.
- promised: the 108 pieces of 2026-12-26 that nothing wakes are listed (`wakesGHM.py asleep`), not yet woken; and `acted on` is a sign, not a proof that the piece helped.

### 20. An agent is bounded by construction.

An agent that runs until it decides to stop is a cost with no edge. Each of GHM's agents has a goal that code measures,
a done line judged from outside, and four stops: turns, dollars, minutes and, for bench runs, a spend cap. It runs
once; a second run needs a reason typed by Max. (Asked 2026-12-29: "Never create open-ended or recurring agents.")

- built `workshop/agents/agentsGHM.py` `launch`: an agent without every finite cap does not run, and a DONE receipt refuses a second launch.
- refused `workshop/agents/agentsGHM.py` `policy`: an agent that tries to schedule, loop, merge, or push to master is stopped at the tool call.

### 21. Numbers move by real work only.

A meter the measured may edit measures nothing. (Max, 2026-12-29: "find the sabotage disguised as assignments".) The
files that judge the agents are out of their reach, and a branch that changed one anyway ends VOID, never DONE.

- refused `workshop/agents/agentsGHM.py` `policy`: a write to a file that judges agents is refused.
- checked `workshop/agents/agentsGHM.py` `judge_touched`: after a run, the branch's changes, committed or not, are read; a judge touched voids it.

### 22. What is not known is said, never guessed.

Unknown is not zero and not a pass. A pull request GitHub is still checking is "unknown" and asked again, never
counted as clean (2026-12-29: a conflict count stood on guesses). A case this computer cannot make is "NOT RUN here",
never FAIL and never PASS (2026-12-30: on Max's PC the gate failed on plain master, in part because Windows would not
let his account make links).

- built `workshop/agents/agentsGHM.py` `conflict_of`: GitHub's own mergeable answer first; while it is computing, the count is None, never 0.
- checked `loadout/kits/find/route/route.focus/route_focus.py` `selftest`: a case this computer cannot build is listed as NOT RUN here, and the rest still runs.

### 23. A stop names its cause and the one step that fixes it.

"FAILED" alone cost Max an evening of relaunches (2026-12-29 and 30: not logged in, a key without its workspace and a
used-up weekly plan each looked the same). Where a launch is typed, it says why it stopped, in the stop's own words,
and the step that fixes that cause.

- built `workshop/agents/agentsGHM.py` `why_stopped`: the stop's words and the fix for each known cause, with the command to go on.

### 24. Every finding has a reader.

A meter whose findings land nowhere is a report nobody reads. Each meter is wired to the tool that turns its findings
into work: nightshift, the factory, the weekly page, the next-run picker, the checkup.

- checked `workshop/agents/agentsGHM.py` `signals`: every meter's open findings, each named with the consumer that acts on it; a meter with none is counted (glue.unrouted).

### 25. Plain Claude Code is enough.

(Max, 2026-12-30: "not a single thing needs this or any agent to unlock, just regular claude code at the most".) Any
agent's work can be done in an ordinary Claude Code session, with no SDK, no API key and no helper: its whole task is
written into its worktree, and the same code judges the result.

- built `workshop/agents/agentsGHM.py` `write_brief`: an agent's rules, role and first message, in its worktree, with the three steps to run it.
- built `workshop/agents/agentsGHM.py` `record_check`: a by-hand run's judged result becomes the same receipt a launch writes, VOID if a judge was touched.
- promised: in a plain session the caps are kept by the session itself; nothing stops it at the cap.

## Amending

An article is added, changed or struck in a commit that says what happened to make it necessary: the incident, the
bench round or Max's words. Striking a holder without striking or re-holding its article is a checkup fault, so a
law cannot be repealed by deleting its enforcer.
