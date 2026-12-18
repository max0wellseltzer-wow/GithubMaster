# Hybrids of the tools: what was considered, what was built, where it lives (2026-12-10 to 2026-12-18)

Asked by Max: "consider if there are any hybrids or larger functional structures you want to build out of the things
we have been making (use things as building blocks mostly but also as inspiration and as a prototype for something
better)". One cloud session (`session_012R3CnbMoi1FH8EK8b8wX51`) did it across twelve repos. This folder is the
record: read it to use what was built, to build one of the crosses that was not, or to run the same method again.

Nothing in GithubMaster imports or runs these files, apart from the one tool GHM gained (`asks.py`, below).

## The rule every cross was held to

Max's house rule for a hybrid (full text and the joints that already existed: `house-rule-and-joints.txt`):
never an average or a copy. Take the GOAL of one parent and the HARDEST LIMIT of the other. KEEP only when the child
beats both parents on a number. A failed cross stays on file as a finding. Title grammar: `child = A x B [operator]`.

## What was built

None of these is a KEEP yet. Each is a working first slice with tests, and each names what is still unmeasured.

| Child | Cross | What it does | Repo and file | Pull request |
|---|---|---|---|---|
| teeth | Ember ladder x Forge mutate [conjugation] | Says how many planted bugs a check command catches, for any folder and any check. A label for the check, not a gate. | forge `forge/teeth.py`; ember `ember/teeth.py` | forge#14, ember#4 |
| quarry | Ember keeper x git history [graft] | Turns commits that carry tests into exams. Each must be red before the commit and green with it, or it stays in the index as NOT fair with its fault named. Fair exams carry the teeth of their check. | ember `ember/quarry.py` | ember#4 |
| answerback | sessions vault UNDONE x decision-menu x Deck ask [conjugation] | Prints what waits on Max as one menu made by code, files his one typed line as answers, and moves answered bullets without editing a card. `deck push` puts the same items on Deck's screens as asks with buttons; `deck pull` files what Max pressed there. | GithubMaster `workshop/vaults/sessions/asks.py` | GithubMaster#409 |
| the Deck joint | Deck sys x Forge, Ember and GithubMaster's proofs | Deck can run Forge and Ember by name, as task steps. The long measurements, and GithubMaster's two long proofs (`verify`, `selftests`), wait for the one heavy-job lock, so two never run at once on a small machine. | deck `deck/systems/forge.toml`, `deck/systems/ember.toml`, `deck/systems/githubmaster.toml` | deck#129 |
| the book-gate bench | Deck brace book x GithubMaster bench rows | Measures what one verdict of the brace book is worth, on real cost rows with planted effects. | deck-lab `bench/gate/book_gate.py` | deck-lab#8 |
| localci | each repo's CI file x one shell script | Runs the Linux half of each repo's CI by hand when GitHub starts no hosted job. | here: `localci/localci.sh` | GithubMaster#409 |

The repos other than GithubMaster are private. The pull requests are drafts until Max says merge.

## How the pieces join

```
a repo's git history --ember quarry--> mined exams (fair, or NOT fair with the fault named)
                                           |  each fair exam's check is measured by
any folder + any check command --forge teeth--> "caught N of M planted bugs"
                                           |  the same label is printed by
                              ember keeper, ember run, ember do (a label only; RIGHT stays RIGHT)

deck sys run forge teeth / ember keeper / ember quarry --> one at a time, under Deck's heavy-job lock

session cards (Left undone, [max]) --asks.py menu--> one menu --Max types one line-->
        asks.py answer --> ANSWERS.tsv --collect.py--> UNDONE.md groups (no card is edited)
                       --asks.py deck push--> asks with buttons on Deck's screens --Max presses one-->
        asks.py deck pull --> ANSWERS.tsv (only when Deck's card log shows a person pressed it)

forge teeth on the tests of forge/teeth.py, deck/run/operate.py, asks.py and collect.py --> the holes closed
```

The larger structure is a loop with a person in it. Work leaves commits. Quarry turns the commits into exams. Teeth
says how sharp each exam's check is. The race (not run here, it costs paid model calls) would then say which preset
does that work best. What a session could not decide goes to Max as a menu line, and his answer comes back as data.

## How to run each

```
python3 -m forge teeth FOLDER --check "CMD" [--files ...] [--cap N] [--timeout S] [--json]
python3 -m ember quarry REPO [--limit N] [--src PREFIX] [--out DIR] [--timeout SECS] [--no-teeth] [--teeth-cap N]
python3 -m ember keeper exams/NAME/exam.toml          (prints the teeth of the exam's visible check)
python -B workshop/vaults/sessions/asks.py menu [-n 7] [--from N]
python -B workshop/vaults/sessions/asks.py answer "ask-xxxxxx: 1 later; 2 yes" --transcript PATH
python -B workshop/vaults/sessions/asks.py deck pull ; python -B workshop/vaults/sessions/asks.py deck push [-n 7]
deck sys list ; deck sys run forge teeth ... ; deck sys run ember quarry ...
deck sys run githubmaster verify ; deck sys run githubmaster selftests        (each waits for the heavy-job lock)
python3 -B bench/gate/book_gate.py --ghm PATH [--n 10] [--cells 96]          (in deck-lab)
bash workshop/research/2026-12-18_hybrids/localci/localci.sh forge ghm        (see the script's first lines)
```

Ember finds Forge through `FORGE_HOME`, or a `forge` folder beside it. Without Forge the teeth label reads
"not measured" and nothing else changes.

## What was measured

Teeth, on Ember's nine exams (visible check, at most 40 planted bugs each, 2026-12-12):

| Exam | Caught | Rate |
|---|---|---|
| intervals | 10 of 11 | 0.91 |
| multi | 25 of 40 | 0.62 |
| calc | 23 of 39 | 0.59 |
| ttlcache | 9 of 24 | 0.38 |
| semver | 10 of 40 | 0.25 |
| rename, sample, shop, textstats | 3 of 7, 1 of 1, 2 of 4, 5 of 7 | too few sites to judge |

All sites of the nine, not capped: 348. The visible checks catch 141 and the hidden tests 308. So 167 planted bugs
pass a visible check that the hidden test would catch (real holes), and 40 pass both.

Quarry (2026-12-18, the files in `measured/`):

| Repo | Commits with tests | Mined | Fair | NOT fair | Teeth of the fair exams' checks |
|---|---|---|---|---|---|
| forge | 7 | 7 | 4 | 3 | 32, 15, 25 and 29 of 40 planted bugs |
| deck | 244 | the 20 newest | 17 | 3 | 0 to 8 of 10 planted bugs each; 58 of 170 in all; the middle exam's check catches 2 of 10 |

The three NOT fair on Forge: one commit's reference needs a steering file the exam strips, one is red on its own
tests, one adds a file that is only named like a test. The three on Deck: two proofs ran over the 300-second bound
(and their tests wrote a `deck` command onto the machine, which quarry named and removed), and one fixture already
passed its hidden test. Fair means only that the exam can be passed and cannot be passed by doing nothing.

Not measured: whether any mined exam is hard enough to separate presets. That needs paid runs. The cheapest first
step is one `bare:haiku` pass on each fair exam.

Answerback, on the real vault (192 cards, 2026-12-18): 152 bullets waited on Max; code marks 130 "anywhere" and 22
"origin session only". The default 7-item menu is 5,336 bytes beside `UNDONE.md` at 85,246. Not measured: whether
Max answers faster.

The "origin session only" rule against two blind readers (2026-12-18, 158 bullets, `measured/origin-second-read.json`):
the readers agreed on 153. Of the 17 they both called origin-only the code had caught 15; of the 136 they both
called anywhere it had flagged 7. Two words were added for the two misses (17 of 17, 9 flagged, on the same
bullets, so not a fresh test).

Teeth on the tests this session wrote (2026-12-18; the same `forge teeth` command before and after the holes were
closed; scripts `harness/teeth-on-our-own-work.js` and the three small fix scripts beside it):

| Code | Check | Caught before | Caught after | What the holes hid |
|---|---|---|---|---|
| forge `forge/teeth.py` | `tests/test_teeth.py` | 48 of 60 | 60 of 60 (every one of its 152 sites planted once: all caught) | behind a linked temp folder a refusal showed the path of a deleted folder; a folder link that leads back was copied 40 deep |
| deck `deck/run/operate.py` | `tests/test_operate.py` | 36 of 60 | 56 of 60 (110 of 120 on a wider sample) | ages rounded up (59 min 59 s read `60m`); a service that had ended read as up; `deck sys stop` came back while the service still ran |
| GithubMaster `asks.py`, `collect.py` | their two selftests | 42 of 60 | 52 of 60 | no bug in the tools; planted bugs that survived in the tools themselves went from 123 to 7 (the tests live inside the tools, so teeth plants in the tests too and the plain rate hides the gain) |

A second reader re-ran each "after" count and got the same number, none of them by timeout. Teeth plants only
inside `def` bodies, so word lists at module level are outside its number: a table of one row per alternative was
added for those by hand (56 more planted bugs, all caught). 5 of Forge's 60 catches are pins of exact lengths or
of error shapes the library does not raise today, so do not read 1.00 as 60 user-visible behaviours.

The Deck bridge (2026-12-18, real Deck at commit f73934b, a scratch Deck home, a scratch copy of the vault): push
made 7 asks, push again none, pull filed nothing. All 158 waiting bullets pushed: each ask Deck listed was letter
for letter and button for button the one push makes; 4 were cut to fit Deck's 400 letters. The path where Max
presses a button ran only against a stand-in program that prints Deck's shapes, because only a person may answer a
Deck ask. Deck's own tests now pin those shapes (`tests/test_vault_bridge_shapes.py` on deck#129).

The brace book's gate (deck-lab `bench/gate/README.md`): at 10 runs per arm over 96 cells it passes a planted 40%
cost cut in 14 and makes 10 wrong calls on pairs with no difference. At 30 runs per arm over 16 cells it passes 11
and makes no wrong call. A decision for Max: register 30 or more runs, or change the three-ways rule.

## What was considered and not built

Fourteen crosses were designed. Each was then checked against the real code by an inspector who had to say whether
it was already built, whether the wiring was real, and whether its number could lose. Nine of the fourteen proposed
numbers could not lose (a parent scored zero by definition, or the plants and the judge had one author). A cross
whose number cannot lose is not yet a KEEP.

| Brief | Child | Cross | Outcome |
|---|---|---|---|
| `briefs/H7.json` | teeth | Ember ladder x Forge mutate | built, in corrected form |
| `briefs/H4.json` | quarry | Ember race bench x assay x Deck brace book x Deck sys | built as Ember keeper x git history |
| `briefs/H13.json` | answerback | sessions vault UNDONE x Deck ask x decision-menu | built |
| `briefs/H1.json` | lawgrade | Deck route ledger x assay | would almost never fire: 2 law breaks in six repos' history |
| `briefs/H2.json` | book-gauge | Deck brace book x autotrade.2 gauge x GHM bench rows | the finding is in hand without the build (the gate bench above) |
| `briefs/H3.json` | wishbone | GHM idea forge x brace book x Deck flows x Ember ladder x assay | the gate cannot fail a wish; `deck gate` and Ember's red-before already say it |
| `briefs/H5.json` | crobrids | brain hybrid record x cross-breed x assay gate | its own number is one assay's gate never runs |
| `briefs/H6.json` | ack | assay x Deck | a guarded door beside an open one; 0 rulings in 77 breaks |
| `briefs/H8.json` | precedent | Assay judge x Forge cut | would rarely speak and mostly be wrong |
| `briefs/H9.json` | prove | brain hybrid record x Deck brace book | a checker for a record kind that holds one file |
| `briefs/H10.json` | rent | primordial soup loop_rent x Deck companions | the hand-made joint list beats the scan (1 of 5 found, 156 noisy names) |
| `briefs/H11.json` | said | owner-closes ledger x saved prompts x deck decide | refuses how Max really decides (he clicks menu options) |
| `briefs/H12.json` | proving-ground | skill run ledger x Forge mutate x apoptosis | MIMICRY of mutation-audit; teeth now covers the need |
| `briefs/H14.json` | fare | leave-ready x budget.plan x opsGHM | forecast misses by 4 to 14 times on large batches |

Each brief holds the full proposal (parents, operator, clash table, smallest slice, the number) and the inspector's
verdict (already built, interfaces checked, repo rules broken, corrections, strongest objection). To build one of
the eleven, start from its `corrections` and `strongest_objection`, not from its title.

The same ledger, in prose, is in deck-lab `docs/IDEAS.md` under "Hybrids of the tools, considered".

brain's own hybrid record (`brain/hybrids/`) was not used: that kind is a cross between a brain file and an outside
source with a web link, and these are crosses between Max's own tools.

## The method, so it can be run again

The workflow runs, each one script in `harness/`. They are kept as they ran: the paths inside point at that
session's scratch folder, so read them as patterns, not as commands.

| Step | Script | What it does |
|---|---|---|
| 1. Map | `map-building-blocks.js` | One reader per repo or area writes a block card: what it is, its interfaces, the data it writes, measured evidence, gaps, links to other blocks, hybrid seeds. Then gap readers cover what the first pass skipped. 21 cards. |
| 2. Design and inspect | `design-hybrids-lean.js` | Seven designers propose two crosses each with the cross-breed operator and the chimera clash table. One inspector per cross checks it against the real code. |
| 3. Build | `build-hybrids.js` | One builder per chosen cross, in its own repo, tests first, committed on the session branch. |
| 4. Review and fix | `review-hybrids-a.js`, `finish-quarry-and-bus.js` | A reviewer runs the code and reports only what it reproduced; a fixer reproduces each finding again, then fixes it with a test that fails before and passes after. |
| 5. Side faults | `deck-launcher-leak.js`, `ghm-parity-diagnose.js` | Faults the work exposed in other tools: fix, two reviewers with different lenses, repair. |
| 6. A second read | `origin-only-second-read.js` | Two readers who cannot see a code rule or its marks label the same items; the rule is scored where they agree. |
| 7. Teeth on your own tests | `teeth-on-our-own-work.js`, then `forge-teeth-skeptic-fixes.js`, `vault-selftest-gaps.js`, `deck-stop-and-bridge-pin.js` | Per piece of new code: count the planted bugs its tests catch, sort survivors into real holes and bugs that cannot change behaviour, write a test for each real hole, count again with the same command. A skeptic then tries to show a behaviour change for five of the "cannot change behaviour" ones and re-runs the count. |
| 8. A joint between two tools | `answerback-deck-bridge.js` | One builder, then two reviewers with different lenses who run it (one tries to file an answer Max never gave, one runs the real other tool and checks every README sentence), then a fixer who reproduces each finding first. |

What the reviews caught is in `reviews/`. Every "breaks" finding was reproduced before it was fixed.

Lessons that cost something to learn:
- A usage limit killed a workflow twice, mid-run. Commit and push each finished piece before starting the next
  stage. What was uncommitted when the limit hit had to be finished a week later.
- Reviews are worth their cost. They found that `forge teeth` could give a perfect score to a weak check, that a
  stopped run left a planted endless loop spinning a CPU, and that the first Deck joint took routes away from four
  older systems while its guard test could not see it.
- A measurement tool that runs other repos' tests is running strangers' code. Quarry's first run on Deck left a
  `deck` command on the machine that pointed into a deleted temp folder. Quarry now watches the PATH folders and
  marks such a commit NOT fair with the path named; Deck's boot script no longer writes that launcher.
- Quarry's proof of one old Deck commit started the machine's real `claude` program, which outlived the proof's
  time bound. Quarry now puts a stand-in `claude` first on PATH and ends what a proof leaves running.
- Timed proofs and a loaded machine do not mix: run one heavy job at a time.
- Green tests are not sharp tests. Three suites written in this same session caught 60 to 80 percent of planted
  bugs, and the gaps hid three real bugs. Count before you trust, and count again with the same command after.
- A survivor called "cannot change behaviour" is a claim. A skeptic who tries to break five of them finds the one
  that was excused too fast (here: one in the vault tools, two in Deck).
- Text copied out of a private repo (commit messages, file lists) does not belong in a public repo, even inside a
  measurement file. The first copy of quarry's index files here held such rows for a few hours on this branch
  (commit c6682afa5); they were cut to numbers in 8cdc76f38. The old rows are still in that one commit of the
  branch's history until the pull request is squashed or the branch is deleted.
- A joint between two tools inherits the weaker guard. The Deck bridge counts a Deck answer only when Deck's own
  card log shows a person pressed it, and the README says in plain words that this stops accidents, not forgery.

## Faults found in other tools on the way

| Where | Fault | State |
|---|---|---|
| deck `deck/interfaces/boot.py` | Deck's own tests, run as root on Linux with no `deck` on PATH, wrote `/usr/local/bin/deck` pointing at the tested copy. From a temp copy that launcher dies with the folder and breaks `deck` for the whole machine. | fixed on deck#129 |
| deck `tests/test_gauntlet_core.py` | One test called `python -m deck` from another folder and only passed where Deck was installed. | fixed on deck#129 |
| deck, the check on Max's PC | Two `test_live` tests (`Everywhere`, `WarmPool`) fail on every run there, `main` included. `test_freeze` and a few other timing tests fail on some runs when several sessions' checks run back to back. No pull request can go green there until these are fixed. | open |
| ember `ember/quarry.py` (found by its own first runs) | A mined test could write a `deck` command onto the machine, and one started the real `claude` program. | fixed on ember#4: a watch on the PATH folders, a throwaway PATH folder first, a stand-in `claude`, strays ended |
| deck `deck/run/operate.py` (found by teeth on its tests) | Ages rounded up; a service that had ended but was not collected read as up, so `start` said already up; on a machine whose `sh` is dash, `stop` came back while the service still ran and a restart made a second copy. | fixed on deck#129 |
| forge `tests/` fixture | An old endless-loop fixture could be left running (41 minutes of CPU seen once). | fixed on forge#14 |
| GithubMaster native ports | `bigwrite_cap` and `again` had drifted from their Python scripts. Found here by hand-run CI. | already fixed on master by PR 410 before this session could report it |
| GitHub Actions | Hosted jobs on the private repos end with zero steps: the account's payments failed or its spending limit is reached. GithubMaster is public and its hosted check runs. | Max's to fix; `localci/localci.sh` covers Linux meanwhile |

## CI by hand

`localci/localci.sh` runs the steps of each repo's workflow file on Python 3.11, 3.12 and 3.13. Results of
2026-12-18 are in `localci/results-*.tsv`: Forge green on all three; GithubMaster's `checks` job green on all three
(368 selftests, the same with Windows newlines, dupes, checkup, surface); its install and apps jobs green; its
native job green except the two parity mismatches listed above. Windows and macOS were not run: the session could
not reach Max's PC.

## What is in this folder

| Path | Holds |
|---|---|
| `house-rule-and-joints.txt` | the house hybrid rule as found in brain, and the joints between tools that existed before this work |
| `briefs/H1.json` to `H14.json` | the fourteen proposals, each with its inspector's verdict |
| `harness/` | the workflow scripts, as they ran |
| `reviews/` | what the reviewers reproduced and what the fixers did |
| `measured/` | quarry's index files, numbers only: one line per mined commit, fair or NOT fair with the reason and the teeth count. The full rows (each commit's message and file names) are in the private `deck-lab` repo, `docs/hybrids/measured/` |
| `localci/` | the CI-by-hand script and its results |

The 21 block cards are not here. They describe the insides of Max's private repos and this repo is public, so they
are in deck-lab `docs/hybrids/cards/`.

## Open, for whoever picks this up

For Max (each is one decision or one click):
1. Merge. Five draft pull requests hold the work: forge#14, ember#4, deck#129, deck-lab#8, GithubMaster#409.
2. The brace book's gate: register 30 or more runs per arm, or change the three-ways rule.
3. Hosted CI on the private repos: the account's payment or spending limit (github.com, Settings, Billing).
4. The first paid quarry step: one `bare:haiku` pass on each fair mined exam, to learn whether any is below the
   ceiling. Until then quarry is a tool with no proof that its exams separate presets.
5. Weak visible checks (semver 0.25, ttlcache 0.38): sharpening them changes the exams, so old race rows would no
   longer compare. Leave them, or add sharper copies as new exams.
6. `deck sys status` exits 1 on a machine without Forge or Ember. Whether the two are required everywhere.
7. The 21 block cards are in private deck-lab. Say "cards too" to have them copied here.

For a session:
1. Windows. Nothing here has run on Windows: `forge teeth` (its own code path for stopping a process tree),
   `ember quarry`, `asks.py`. Run each repo's tests on the PC before trusting them there.
2. The Deck check on the PC is red on `main`: see the faults table. Fix the two `test_live` tests first.
3. The Deck bridge on the PC: `asks.py deck pull`, then `deck push -n 3`, let Max press one button, `deck pull`
   again, and check the row in `ANSWERS.tsv`. Until then the pressed-answer path has only met a stand-in Deck.
4. The eleven crosses not built: start from a brief's `corrections`.
5. A race on mined exams (after the paid step above says one is worth it).
6. `ember keeper` and `ember race` on a mined exam have no leak watch and end no left-behind process; quarry's
   proof has both. A full stop typed where `;` was meant (`1 later. 2 done`) still reads as one free answer.
