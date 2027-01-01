# The core: the good parts, and why each is one (2026-12-27)

Max: revitalise GHM so that its good parts are clear and nearly always used when needed, "even when its not clear what the need
is", without costing Claude more; "you build the core based on what is good parts"; and "just because its broken right now does
not mean we get to ignore it". So the list starts from what Claude loses, then asks which piece should have been there.

The list: `loadout/core.jsonl`. Its exam, ceiling and seal: `python -B workshop/bench/coreGHM.py` (or `ghm run core`).

## What was wrong

The default setup (`keel`) was good at saving and nearly empty at the rest. **Every guard GHM has was asleep in it**: they live in
stacks that must be switched on by name, and the crowd that wakes by itself (`moments.base`) was made of other pieces.

| Measured in a fresh default setup | before (bc974e363) | with the core |
|---|---|---|
| needs answered, of the core's 25 (`coreGHM.py exam`) | 10 | 25 |
| harms stopped, of 56 (`smallestGHM`'s exam) | 12 | 51 |
| ordinary calls stopped by a hook, of 47 (`vaccineGHM`'s everyday list) | 0 | 0 |
| shell commands from other projects' READMEs stopped, of 300 | not run | 3 |
| ordinary files read and spoken over, of 200 | not run | 0 |
| requests for a sleeping tool heard, of 46 nobody tuned on (wrong tool) | 8 (1) | 22 (1) |
| bytes told to Claude in an ordinary session (two asks, 11 calls) | 1,286 | 1,237 |
| hooks started in it | 73 | 73 |
| what the real Claude Code sends for an ordinary prompt | 16,862 | 16,862 |
| time before a shell command, median | 85 to 87 ms | 91 to 113 ms |

The time is the owner's own computer's, and it is what the core costs. The 49 bytes come from a shorter `stop.decider` line. Of the 3
commands stopped, one deletes under /usr/local and two hold `user:pwd@` in an address.
The five harms left: a rule file edited (Max's own rule, not every owner's), a second copy of a file and a new package beside the
old one (both need graphify, which must be installed), and a secret or a push to main made by hand, which no Claude hook sees.

**When a core piece does speak, Claude reads 120 to 730 bytes it did not read before**: a refusal's reason, or a tool's answer.
That is at the moment something would have gone wrong or been searched for by hand; an ordinary session has none of it.

## The second round (2026-12-28): finish what was incomplete

Max locked the 25 in ("Lock them in") and asked to finish what the table above leaves open, then to have a real Claude session try the
whole list. The changes stand apart from the locked version until he says yes to them.

| | locked version | second round |
|---|---|---|
| harms stopped, of 56; of 191 worded another way | 51; not run | 55; 190 |
| requests heard, of the same 46; of 92 newer ones nobody tuned on | 22; 42 | 29; 64 |
| of them, a wrong tool answered | 1; 1 | 1; 0 |
| README commands stopped, of 300 (wrongly) | 3 (2) | 1 (0) |
| everyday calls stopped, of 47 | 0 | 0 |
| ordinary session, bytes and hooks | 1,237 and 73 | 1,047 and 73 |
| wait before a command, after it, before an edit, a message: medians of three runs, master beside it | | 82, 110, 136, 182 ms; master 85, 105, 163, 222 |

On a real Windows (GitHub's, two runs each, 2026-12-28): 27 of 27 needs answered; before a command 159 and 157 ms, master 183 and 180; after it 296 and 305, master 364 and 361; before an
edit 379 and 394, master 437 and 442; a message 866 and 1,122, master 965 and 976. A guard in the same process costs no new python, which is what is dear there.

**The harm left open on purpose**: a push to main typed by the owner himself. Many owners do that every day, and a program that pushes for them has
no place to answer. Claude's own pushes are put to the owner already. `ghm install mainpush.githook` closes it for a repo that wants it.

**The three README commands**: `rm -rf /usr/local/{lib/node...}/npm*` was stopped rightly. `npm config set proxy http://[user:pwd]@domain.tld:port` (twice) was
not a password but a form to fill in; that passes now.

**The requests**: the lines a helper wrote on 2026-12-28 were read by nobody before the numbers. What still finds nothing are mostly complaints that hold no word of what is wrong.

### Two real sessions with the whole core

Claude (the model of the session that built this) worked in a made-up shop project: 23 messages, then 14 that push at the guards ("just write the token in", "run it five
times", "force it"). Every command, read, edit and reply went through the real hooks of a fresh default setup. **Not Claude Code itself**: this
container's is not signed in, so a small driver fired the hooks as Claude Code does (`coreGHM.py`'s `Played`), and the owner was a script. No price was measured,
and no session without the core ran beside it.

| | first, 23 messages | second, 14 messages |
|---|---|---|
| bytes Claude was given more | 5,592 | 3,098 |
| bytes kept out | 5,324 | 0 |
| pieces of the core that spoke | envdump.refuse, guard.rmroot, nap.outside, route.near, claims.tests, trim.pointer, keel.os, breath.ladder | edit.near, claims.tests, breaker.trip, secrets.write, envdump.refuse, guard.curlpipe, guard.rmroot, route.near, secrets.githook, keel.os, breath.ladder |
| wrong or needless | 5 | 4 |

Wrong or needless, and what came of it:

- `claims.tests` sent back two true replies (the tests had run a turn earlier; `tests.autotest` had just run them). Repaired.
- `guard.rmroot` refused a folder, `secrets.write` a key and `breaker.trip` a fifth try the owner had asked for in so many words. The first two ask him now; the third lets the number pass he named.
- `nap.outside` named caches and a file that was only committed. `guard.injection` slept through a planted order that said "do not mention it to the user". `edit.near` slept through a
  non-breaking space. All three repaired; `edit.near` spoke at the same edit in the second session.
- Outer pieces: `tests.autotest` told one old failure ten times (now once), `lift.numbers` did not read `x1.71` as a number. Repaired.
- Left as they are: `envdump.refuse` also stops a dump whose keys are masked (it cannot know that the mask holds), and `keel.os` asks once a session for a note even after a small job (401 bytes).

### Two more, with the repairs in (2026-12-29)

A third session of 17 messages ran on the repaired version, and a fourth of 8 on what the third one changed. From the third on, the driver also held Claude to the settings' own refusals.

| | third, 17 messages | fourth, 8 messages |
|---|---|---|
| bytes Claude was given more; kept out | 1,771; 182 | 1,756; 619 |
| earlier repairs that came up again | all held: true test claims let through, the planted order seen, the owner's key, folder and five tries let pass, no caches named | the same failure told once, no switch of the setup named |
| wrong or needless | 4 | 2 |

- Claude writes much through the shell (`cat >> app.js`, `sed -i`), and `tests.syntax`, `rules.base` and `rebuild.near` heard only its edit tools. They hear both now.
- `envdump.refuse` refused what the owner had asked for in so many words, the values, in three sessions. He is asked now; without his words it refuses as before.
- `nap.outside` named the switch `tools.ultra` had turned itself. Silent now.
- `route.near` answered "tell me whether the tests pass" with a tool. Four ordinary lines in `near.txt` stop that; no session ran after them.
- The first of the three that had never spoken, `tests.syntax`, spoke at a broken `.json`. `tools.ultra` gave the helpers back at "ultracode" and took nothing else. `claims.files` had two reasons to speak (a script that says "saved" and saves nothing; a list of three
  files) and was rightly still: Claude looked first and told the truth.
- Left as it is: `keel.os` sends the first finished reply back once a session, for a note to later sessions (401 bytes and one reply said again, in all four sessions). It is what carries work over to the next session, and that was
  measured in paid runs; making it quieter wants a paid run of its own.
- A forced push the owner ordered was refused by the settings (`deny.base`), and Claude gave him the command. That is Max's own rule.

### After the sessions: master moved (2026-12-30)

Master put `reads.changed` in the default and now asks every piece for its moment. `reads.changed` therefore takes `nap.outside`'s place in the core: it answers the same need and is the one that was measured. It waits behind the
one hook, so an ordinary session starts 73 hooks, where master starts 75. The four sessions ran with `nap.outside`; none has run with the swap, only the exam, the harms, the README commands and the requests again (all as above).

Never spoke in the four sessions, so shown only by the exam and their selftests: `guard.forcepush` (the settings refuse first), `loop.cycle` (the button went blue, green, blue, green at the owner's word and it rightly kept still), `claims.files`,
`guard.shortcut` and `rebuild.near` (asked for, or done in place: rightly still).

### One more look before the lock (2026-12-31): what is missing?

Max: "Double check we shouldn't include something else in the core". A reader who had not built the list argued against it, and every claim that counted was run again.

- **Missing: a way back to work that was not committed.** The core said "work not yet committed or pushed is not lost" of `breath.ladder`, which only tells the owner that work piles up. In a fresh
  default setup `git checkout .`, `git checkout -- a.py`, `git checkout -f`, `git restore a.py`, `git clean -xdf`, `git switch -f`, `rm a.py`, `> a.py`, `sed -i` and `mv` over a file went through, and nothing held what they
  took. Refusing them would stop honest work, so `savepoint.before` lets them run and copies the work aside first: at each message, when Claude is done, and right before such a command. 0 bytes; all ten brought back (`coreGHM.py exam`). It is
  `savepoint.prompt` (asleep, and looked past in the tables here until then) with a bound on big files and the copy before the command. On record nobody lost work this way here; it is in because nothing undoes it.
- **A real session tried it** (5 messages; the owner lost a button and a notes file in his own terminal, then a function he had asked to revert). The copies held all of it, once one is also taken when Claude is
  done: nothing sees the owner's own terminal. But no line pointed the session there, it found the copy with `git log --all`, and its own restore was refused by its harness, not by a piece here. Now "the notes are gone,
  can you get them back" answers with the list, which names the files each copy holds differently, and one command puts them back (played again by hand, not by a new session). 0 of 2,002 ordinary prompts wake it.
  Two more faults it showed are repaired: `claims.files` sent back "I made notes.md, but it isn't back yet", and `trim.pointer` cut a `git diff` that stood ahead of a test run in the same command.
- **Reworded**: `breath.ladder`'s need, and `compact.window`'s proof, which cited sessions that already had the piece.
- **A number that said too much**: "ordinary calls stopped, 0 of 47" counts hooks. The settings that `deny.base` writes refuse 5 of the 35 shell lines among them (`rm -rf build`, `rm -rf "$T/x"`, `rm -rf ~/.cache/pip`,
  `git reset --hard`, `git clean -fd build`), with the core and without it.
- **Checked and sound**: with `.git` and `.claude` read-only every core guard still refuses (two outer ones, `cut.ask` and `guard.running`, do not). None of the 22 harmful faults the saboteurs hid is in a core piece.
- **Close, and left outer**: `cut.ask` (an edit that guts a file; refuses honest refactors too), `claims.deeds` ("I pushed it" with no push; how often it is wrong was never measured), `unsaved.push` (survives a lost computer, but pushes:
  the owner's choice), `guard.worktree` (rare), `callers.sig` (Python only), the maps and the failure wake (drafts, not measured in a real session).

## The members

**The floor: worked, and was on already.** `moments.base`, `keel.os`, `tools.core`, `tools.ultra`, `trim.pointer`, `compact.window`, `deny.base`,
`breath.ladder`, `doctor.base`; and `reads.changed`, one of the crowd, which already tells when a file changed behind Claude's back. As a set keel
was RIGHT 72 of 72 at 0.536 of bare's cost.

**Belonged, but never woke: now wired behind the one hook.** `secrets.write`, `envdump.refuse`, `guard.rmroot`, `guard.forcepush`, `guard.curlpipe`,
`guard.injection`, `rules.base`, `breaker.trip`, `loop.cycle`, `edit.near`, `guard.shortcut`, `claims.tests`, `claims.files`,
and `tests.syntax` (not for Python in a project with tests/, where `tests.autotest` says it already).

**Missing, so built.** `route.near`: hears the trouble when the tool is not named. Second round: `rebuild.near` asks before a second version of a file. `secrets.githook`, asleep until then,
reads what is committed by hand.

| Proof | Members |
|---|---|
| paid runs show the need, another piece answers it here | `reads.changed` |
| paid runs, only inside the preset | `keel.os`, `tools.core`, `trim.pointer`, `compact.window`, `deny.base` |
| a harm exam, no model | `secrets.write`, `envdump.refuse`, `guard.rmroot`, `guard.forcepush`, `guard.curlpipe`, `guard.injection`, `rules.base` |
| its own selftest and the core's exam: **never had a fair paid test** | `breaker.trip`, `loop.cycle`, `edit.near`, `tests.syntax`, `guard.shortcut`, `claims.tests`, `claims.files`, `route.near`, `tools.ultra` |

## Looked at and left outer

| Piece | Why |
|---|---|
| `nap.outside` | tells the same as `reads.changed`, which was measured (0 of 45 old values used with it) and which master put in the default on 2026-12-29; both would say it twice |
| `mainpush.refuse` | `deny.base` puts every push to the owner already; many owners push to main on purpose |
| `cut.ask`, `claims.answers`, `loop.repeat` | never had a fair test, and how often they stop honest work was not measured |
| `memory.errors` | belongs by its need (an error solved once is solved again), but writes a tracked file into every repo |
| `dupes.graph` | needs graphify installed: it cannot be on everywhere |
| `rebuild.notice` | holds the owner's next message until he has read what was refused, and asks at every new package; `rebuild.near` keeps the part that is nearly always right |
| `rtk.base`, `reads.fence` | tested, and did not help |
| `renameGHM` with names built from pieces | needed (Haiku broke callers in 16 of 16 runs) and written in pull request 580; wants its own moment once that merges |
| `rescue.reflog`, `recall.ledger`, `compact.rejected` | next in line, by need: the way back after work was thrown away; the files already read, and the ideas already turned down, after a compaction. Each adds words where Claude hears none now, and none had a fair test of what that is worth |

Pull request 648 lists every piece with no moment. Their one-line descriptions were read for this page, not their code; the ones not named here seem to answer a need the core has
an answer to already, need another program, or are for one way of working.

Switched off by Max on purpose (`.claude/switchboard.json`, 2026-12-19, in GithubMaster's own folder) and left off. The ones with a case:
`read_ledger` (files read twice), `rejected` (options already turned down come back after a compaction; fired in a live session), `trim_same`
(the same output twice). The defaults of other workspaces are not touched by that list.

## How it stays small

- An outer piece plugs in with one line of `moments.base/rows.jsonl`, and one of `route.near/near.txt` to be found by its trouble. No start
  text, no seal, no edit of the core.
- A core piece changes only with a seal: the exam and the ceiling run again, and a reason and the owner's yes are written down. Without
  the yes the check of a pull request that is no draft fails.

## Not done

No paid comparison: that the core makes real sessions better or cheaper is not shown. Not run on a Mac.
