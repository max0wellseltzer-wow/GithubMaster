# The ring: githubmaster rework1, living here

githubmaster rework1 is a second GithubMaster made from the domains of this one: small blocks of code that plant mistakes in
themselves, write the tests that are missing, drop the code nothing can tell is there, and judge the result. It was
built on 2026-12-24 and crossed back into GithubMaster on 2027-01-01. `../ringGHM.py` is how GithubMaster uses it.

| File | What it is |
|---|---|
| `floor.py` | the ground: reads the blocks, runs them, 40 plain tools |
| `world.blk` | the living generation (9): 112 blocks. The ring wrote part of itself: never edit it by hand |
| `law.blk` | 167 sealed examples the ring was never shown |
| `bridge.py` | a Python function becomes one of the ring's blocks, and comes back |
| `grain.py` | which functions only compute, and what a selftest hands them |
| `organs.py` | the ring's organs turned on Python |

All of it is copied from the rework1 repo and not edited here. `python -B workshop/bench/ringGHM.py check` says whether it is whole.

## What GithubMaster uses it for

1. **The tests nobody wrote.** `ringGHM.py tests FILE`: a call, today's answer, a wrong version's answer.
2. **An answer under each survivor.** `mutantsGHM.py` lists the planted bugs a selftest misses; the ring adds the call that sees them.
3. **What did today's change move?** `ringGHM.py changed`, and a note in every `verifyGHM.py`. It fails nothing.
4. **Is this function here already?** The same note names an older function that answers alike, whatever it is called. `twins` lists them all.
5. **Where are the tests blind?** `blind`, and the worst twenty go on the agents' list of work (`agentsGHM.py signals --slow`).
6. **Code with no test that says why it is there.** `needless`: it goes, or it gets its test.
7. **Calls that end in an error** one word away from real ones: `crash`.
8. **A guard questioned from outside**: `guard NAME` asks what it is least sure of, and shows the pairs of lines where the answer turns.
9. **The rest of a half-filled column.** route.hands' `fill people.csv name mail`, from the two rows you filled. No model.
10. **Code from examples**: `ghm run ring like "max smith -> smith, max; ann lee -> lee, ann"`.

## Numbers (2026-12 to 2027-01-01, 4 CPUs)

| Use | Measured |
|---|---|
| all of it | 1,020 functions that only compute, in 317 files: 54,556 mistakes planted. Their selftests' own calls see 43,401 (80%); 3,941 more would show with 1,196 new lines. About 6 minutes for everything, 10 s to 30 s for one file, then kept until the file changes |
| tests | 14 pieces drawn at random, each mistake planted in a copy and judged by the piece's real selftest: 926 of 1,250 seen, and 174 of the 324 missed would be seen with the ring's 91 lines |
| tests, kept | `guard.running` 76 to 100 of 120 with 7 tests, `memory.errors` 102 to 126 of 166 with 8 |
| the breaker | of 629 one-line mistakes GithubMaster really made and mended, the ring's breaker can make 83 again, `mutantsGHM`'s 1 |
| changed | 62 past changes to such functions: an answer moved in 53, and in 16 of 17 that were repairs |
| twins | 20 pairs in 2 minutes. "The last part of a path" stands in eleven files under eight names |
| needless | 37 of the listed bits taken out: 36 times the piece's real selftest stayed green. Most have a reason, and no test that says it |
| crash | `meter.glance`'s status line died on a helper's progress row (mended) |
| guard | `guard.curlpipe` lets a download run after `sudo -u root`, `timeout 5`, `nice -n 5`, `env -u X` or `xargs -I{} bash -c {}`. The mend is written and waits for the owner: a sealed core piece |
| fill, like | 13 of 15 everyday columns (name order, mail addresses, file endings, sums), in well under a second |

Tried and left out, because they added nothing: its lines beside `looserGHM`'s lists (61 damaged guards, 0 seen only by them), a
native guard against its Python twin (3,000 lines, 0 differences), kinds of mistakes mined from the history, and guards grown
by the ring (GithubMaster's own are far better).

Not seen: a function that reads a file, a clock or git. A mistake that no small change makes. Whether today's answer is right.
