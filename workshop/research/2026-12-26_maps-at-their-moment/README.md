# Maps at their moment: the right map comes up by itself, 2026-12-26

Max, 2026-12-26: "ghm is to big for a claude to know all its tools. What happened to our badass graphify maps? Why does claude
not search and utilize GHM like it used to when given new tasks?", "we need to come up with multiple intelligent compromises
where the maps get automatically used when they are likely needed", "hooks are our best friends here, code is king".

**Verdict.** `maps.base` answers at five moments with a few lines made by code, 0 bytes at start. On requests it had never seen it
spoke on 74%, named a file that really was changed in 83% of those, and spoke wrongly on 3.1% of ordinary requests about other projects. No
model is called. Not measured: whether a real session is cheaper or better for it. That test is ready, and waits for the owner's yes (below).

## Why Claude stopped using the maps

The graph was made, and nothing asked it. The big start map cost bytes in every session and Claude Code cut it to a preview; the
rest was words telling Claude to go and look. GHM's own maps (`workshop/maps/`) were read by nobody and made again by hand: the atlas still
drew 441 pieces when there were 351.

## The five moments

| Wakes when | Hands over, once |
|---|---|
| a request names something here, or is clearly about it | where each name is; up to three files that answer to the words |
| a search found nothing, or a fourth one in a row without an edit | the name it was one slip away from, or files not seen yet |
| a new code file is written | what already does that; an exact copy of a function is refused once |
| a file or definition that five or more others use is about to change | who uses it, and its tests |
| a compaction dropped what was open | the files this session was changing |

In a repo of fewer than 25 code files only a lost search and a change others depend on are answered: the rest is one search away, and would cost more than it
saves (2026-12-31).

They are one row of `moments.base`, so `keel` has them. Off: `ghm moments off maps.base`, or `GHM_MAPS=0` for a session.

## Which maps were worth joining

Later commits' first lines (the design half) as requests; each source of words switched on alone.

| Map | Joined? | Why |
|---|---|---|
| graphify's graph | yes, where graphify is installed | exact on where a thing is (11,661 of 11,661 definition lines) and on calls between files (98.6% real), but it holds 60% of them: files are read as well |
| the files' own names, first lines and docstrings | yes: they do nearly all the work | alone they already spoke on 446 of 678 and were right on 354 |
| first lines of past commits | yes, at a quarter weight | right answers up from 124 to 129 of 200, no more false ones |
| the Gamify study map's 33 ideas | yes, now `workshop/maps/IDEAS.md` | plain words for what the code is for; +2 right, no false ones |
| the Gamify study map's list of when each piece wakes | yes, made new as `WAKES.tsv` | as search words it made answers slightly worse, so it is only told as a fact when a piece is named. Read from real installs: 330 pieces |
| the study map's picture and score sheets | no | they repeat the atlas, with older numbers |
| GHM's READMEs and `PIECES.md` | yes | +13 right for 1 more false in 501 |
| `ASKED.md` | yes, left out of the tests | it quotes the requests |

The Gamify copies came from a private folder. Only ideas in new words and facts read from this repo went in.

## How it was tested

    python -B replay.py held        # the half no rule was set on. design: the half they were set on
    python -B graph_truth.py .      # graphify's graph against names and imports read with ast (needs graphify-out/)
    python -B ms.py <workspace> <file> <name> "<its line>"
    python -B loadout/kits/find/maps/maps.base/install.py --selftest

`replay.py` gives the map past commits only up to 2026-12-18 and asks it with the first lines of later ones, so no request can find itself.

| held half | asked | spoke | right file named | median bytes |
|---|---|---|---|---|
| later commits | 202 | 150 (74%) | 125 (83%) | 409 |
| ordinary requests about other projects | 999 | 31 (3.1%) | none can be | 318 |

The held half was looked at more than once: the first look had 5.9% false, and two repairs followed, set on the design half: everyday
chores (merge, push, install ...) no longer make a request sure, and a long file no longer answers everything.

Commit lines are tidier than a person's words. On 12 questions in the owner's kind of words, written after the last repair, it spoke on 7 and was right on
6; it said nothing to 5. Silence is the usual miss, and then the session's own search takes over as before.

### What it costs

Each hook event of a fresh `keel` workspace, maps off and then on (`ms.py`, median of 7, on a 4-core Linux machine):

| Event | GithubMaster itself, 2,000 files | A repo of 5 files | Bytes to Claude, big / small |
|---|---|---|---|
| request that names something | 430 to 462 ms | 223 to 238 ms | 228 / 0 |
| ordinary request | 405 to 440 ms | 219 to 236 ms | 0 / 0 |
| search with a slip in the name | 81 to 124 ms | 80 to 122 ms | 299 / 0 |
| search that finds | 78 to 112 ms | 78 to 115 ms | 0 / 0 |
| edit of a definition others use | 234 to 258 ms | 171 to 155 ms | 492 / 0 |
| new code file | 253 to 265 ms | 163 to 165 ms | 0 / 0 |
| any other command | 109 to 102 ms | 76 to 78 ms | 0 / 0 |
| session start | 11.3 to 9.8 s (noise: the map is made in the background) | 483 to 508 ms | 0 more / 0 more |

In the core's ordinary session (`coreGHM.py cost`, 2026-12-31) the maps add 0 bytes and 0 hooks, and a message waits 23 ms longer: 179 beside 153.

A hint of 400 bytes is about 110 tokens, read again on every later turn. It pays for itself when it saves about one search in nine.

### How hard it is to break

About 140 cases in the selftest: broken, missing, half-written, stale and huge graphs; a corrupt or locked map; file names and docstrings
that read as orders; paths outside plain characters or the repo; odd events; eight hooks at once; a clock past its limit.
`mutantsGHM.py maps.base` planted 150 small bugs: the selftest caught 98 (65%; GithubMaster's own pieces: 72% pooled). About twenty tests were added for
what got past, and the count was not taken again. Much of what is left changes nothing a session sees: a cut one letter later, a temporary file not swept.

## Ties

A tie is a best answer that is too good to drop and too weak to say. In the held half that is 47 later commits (a right file is among the choices in 30) and
300 ordinary requests. The free rule is on: the session's own first search is added to the request, and if that settles it, the map speaks. A small
judge fitted on the ranking's own numbers was worse than the plain rule and is not used. Haiku is built (`GHM_MAPS_JUDGE=1`)
and off, because it would be asked on nearly one ordinary request in three.

## Not run: the paid tests

They cost real usage and wait for the owner's yes. About $1 together at list price; stop at $2.

    python -B paid.py          # says what it would do
    python -B paid.py --try    # free, three minutes: the two arms' hooks at four questions, no model. 2026-12-30: 209, 503, 449 and 0 bytes with maps, 0 without
    python -B paid.py --pay    # 12 questions, maps on and off, six rounds, then Haiku on 100 of the ties; it stops before $2

It needs a computer where Claude Code is signed in.

Where-is questions on this repo cost $0.0031 a session over 1,215 Haiku runs. Maps stay on if right answers do not fall and the cost a right answer does. Haiku goes on
only if it names a right file more often than the free rule and answers "none" to ordinary requests.

## Left open

- Windows and Mac: only GitHub's own runners. The first Windows run found a real fault: a map that another session had open could not be replaced. It is
  now written into instead, and nothing leaves it open. No real Claude session has used it anywhere.
- Where the core's `route.near` is on, as in `keel`, the map leaves naming tools to it (2026-12-31), so the numbers above hold a few hints fewer of that kind.
- Python gets who uses what from the files. Other languages get it from graphify's graph, or not at all.
- Met on the way and mended on master too: with graphify's graph present, the check for double names counted functions inside functions.
