# Novel arrangements: new ways to network and organize GHM (2026-12-19)

Asked by Max: brainstorm and build new ways to network, arrange and organize GHM, using three harnesses.

## The three harnesses

Each harness was a throwaway clone of this repo (`git clone --shared`) with a GHM stack applied by `ghm apply`, then one
headless `claude -p` session given the same common brief plus one arrangement to build. Each built one read-only,
standard-library script over GHM's real contents and ran it. All three scripts were re-run in this checkout.

| Harness (stack) | Built | $ | turns | minutes |
|---|---|---|---|---|
| `frugal` | `niche-ecology/`: pieces as species, hook events as niches | 2.76 | 57 | 8.8 |
| `frugal` + `scouts` | `negative-space/`: the repo organized by what is missing between pieces | 1.56 | 26 | 5.7 |
| `frugal` + `rigor` | `law-coordinates/`: every piece placed on a grid of CONSTITUTION articles x session moments | 1.61 | 31 | 5.9 |

One run each, so the cost column is not a stack comparison (Article 6).

Harness finding (Article 13): the layout guard refused Write in each clone's main folder. The `frugal` session obeyed
and moved into a worktree (the most turns and dollars). The `scouts` and `rigor` sessions wrote the same files with
shell heredocs instead, and said so in their READMEs. The guard holds Write/Edit, not a Bash heredoc.

## Run

    python -B workshop/research/2026-12-19_novel-arrangements/niche-ecology/niche_ecology.py      # 0.5 s
    python -B workshop/research/2026-12-19_novel-arrangements/negative-space/negative_space.py    # 0.7 s
    python -B workshop/research/2026-12-19_novel-arrangements/law-coordinates/law.py             # 2 s; also: where N, who PIECE

Each writes only its own report (.md) and picture (.html) beside itself. Findings and caveats: each folder's README.

## Where the three agree

Three independent lenses point at the same things:

- **A dormant tail.** 78 species in no stack and no preset (ecology); 79 islands, 72 of them kits, in no stack and
  never co-changed (negative space); 183 of 373 kits serve no article even by loose keyword (law). The tail is mostly
  `kits/`, and whole families (`kits/test/lift`, `kits/remember/sleep`, `kits/limit/cache`) sit in it.
- **Copies instead of names.** 1,824 species pairs occupy identical niche sets (ecology); a 5-piece dupes/rebuild core
  repeats in 6 stacks and a 7-piece fractal/rtk core in 5, unnamed (negative space). Both say: name the shared part once.
- **`kits/limit` is one organ with no stack.** Its pieces co-change but are never stacked together (negative space),
  and `deny.base`, the top keystone (ecology), is also the top broker of holes.
- **SessionStart is full.** 89 species; a 37-species SessionStart-only guild; the newest start-load fixes arrive as
  more SessionStart species (ecology).

To check, not yet checked: four `route.*` pieces match the `Task` tool and none match `Agent` (ecology).

## Brainstorm: further arrangements, not built

1. **Phylogeny.** A tree of life of pieces from text distance and git birth order. Convergent evolution (two lineages
   reaching one function) is a twin the dupes checks cannot see, because the names and code differ.
2. **Metabolism.** Each piece's reads and writes (files, ledgers, `.git/` notes) as a food web. An output no piece
   or person reads is waste; an input nobody writes is starvation. Built 2026-12-23: `workshop/bench/metabolismGHM.py`
   (outputs); `blocksGHM.py loose` lists the starved inputs.
3. **Vaccination record.** Past incidents (handoffs, Article 15 tests) as antigens and guards as antibodies: replay
   each incident against each guard and map which incidents nothing would catch today.
4. **Start-byte market.** Pieces bid for SessionStart bytes with their measured lift; a stack is whatever clears a
   fixed byte budget. Rent made literal (Article 11).
5. **Session score.** A session's hook firings drawn as a musical score, one staff per event. Recurring
   "dissonance" (two pieces firing on the same moment and contradicting) shows up as a pattern, not a log line.
6. **Strata.** Start text as geological layers by birth date: which era each byte a session reads comes from, and
   how much of today's start is fossil.
7. **Seasons.** Pieces that only matter in some phases (bootstrap, big build, proving, pruning: the eras in
   `2026-12-13_cross-pollination`) hibernate outside them and wake on a signal, instead of being installed or not.
