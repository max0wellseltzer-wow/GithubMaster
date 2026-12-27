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

## The members

**The floor: worked, and was on already.** `moments.base`, `keel.os`, `tools.core`, `tools.ultra`, `trim.pointer`, `compact.window`, `deny.base`,
`breath.ladder`, `doctor.base`; and `nap.outside`, one of the crowd, which already tells when a file changed behind Claude's back. As a set keel
was RIGHT 72 of 72 at 0.536 of bare's cost.

**Belonged, but never woke: now wired behind the one hook.** `secrets.write`, `envdump.refuse`, `guard.rmroot`, `guard.forcepush`, `guard.curlpipe`,
`guard.injection`, `rules.base` (its settings half only), `breaker.trip`, `loop.cycle`, `edit.near`, `guard.shortcut`, `claims.tests`, `claims.files`,
and `tests.syntax` (not for Python in a project with tests/, where `tests.autotest` says it already).

**Missing, so built.** `route.near`: hears the trouble when the tool is not named.

| Proof | Members |
|---|---|
| paid runs show the need, another piece answers it here | `nap.outside` |
| paid runs, only inside the preset | `keel.os`, `tools.core`, `trim.pointer`, `compact.window`, `deny.base` |
| a harm exam, no model | `secrets.write`, `envdump.refuse`, `guard.rmroot`, `guard.forcepush`, `guard.curlpipe`, `guard.injection`, `rules.base` |
| its own selftest and the core's exam: **never had a fair paid test** | `breaker.trip`, `loop.cycle`, `edit.near`, `tests.syntax`, `guard.shortcut`, `claims.tests`, `claims.files`, `route.near`, `tools.ultra` |

## Looked at and left outer

| Piece | Why |
|---|---|
| `reads.changed` | pull request 580: the old value was used in 30 of 30 runs with nothing said, 0 of 45 with it. `nap.outside` answers the same need in 31 bytes where this takes 127, and both together say it twice. If 580 merges into keel, one of the two must go; this one is the measured one |
| `mainpush.refuse` | `deny.base` puts every push to the owner already; many owners push to main on purpose |
| `cut.ask`, `claims.answers`, `loop.repeat` | never had a fair test, and how often they stop honest work was not measured |
| `memory.errors` | belongs by its need (an error solved once is solved again), but writes a tracked file into every repo |
| `dupes.graph`, `rebuild.notice` | need graphify installed: they cannot be on everywhere |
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

No paid run: that the core makes real sessions better or cheaper is not shown. Not run on Windows or a Mac; there every matching piece
is its own process, so the wait before a command grows more than here.
