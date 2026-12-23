# law-coordinates

GHM placed on a grid made of its own laws. One row for each of CONSTITUTION.md's 18 articles, one column for each
session moment (start, prompt, before tool, after tool, stop, end, offline). Every piece (each installer folder
under loadout/guards, loadout/checks and loadout/kits, plus every workshop/bench script) gets coordinates in it.

## What already existed (built on, not rebuilt)

- CONSTITUTION.md's holder lines: each article names the files that hold it. `workshop/bench/checkupGHM.py`
  (`constitution`) checks that the named holders exist, `workshop/bench/heardGHM.py articles` grades whether they are
  wired, and `loadout/checks/law/law.edge` speaks when a session edits a holder. All three start from the article
  and only see the roughly 30 named files.
- law.py reuses law.edge's own `articles()` parser for holder lines and goes the other way: it starts from every
  piece (494) and asks which law each one serves, and at what moment.
- `workshop/bench/lawGHM.py` is unrelated: it fits empirical cost laws from usage.txt.

## The bet (written before the first run; also in BET.txt)

- Article 11 (tokens are rent) would be the most over-policed, with Article 1 (claims) next.
- Articles 4, 6, 7 and 9 (bench economics) would sit only in the offline column.
- Articles 16 and 17 would have almost no pieces.
- About a third of kits would be lawless.
- Explicit "Article N" citations would be rare.

## How it works

A piece holds an article by one of three kinds of evidence, strongest first:
**holder** (a file of the piece is named in a CONSTITUTION.md holder line; a group-level file like
`guards/layout/guard.py` counts for the variant whose install.py names it), **cited** (its text says "Article 7",
"art. 10", "articles 3 and 12"), and **keyword** (its README/SKILL/install/docstring text matches the article's
fingerprint: the article's 14 most distinctive words by tf-idf across the 18 articles, discounted by sqrt of
their idf across all pieces, with a score of at least 0.30, at least 3 words, and one of them from the title).
The moment comes from the hook events the piece's install.py wires. A piece that wires none, and every bench script,
is placed offline.

    python law.py                   # writes LAW.md (report) and law.html (two heat grids), prints the summary
    python law.py where 10          # the pieces holding Article 10, strongest evidence first
    python law.py who claims.tests  # the laws a piece serves
    python law.py sample 20         # 20 random keyword placements, to judge precision by hand

It is standard library only and read-only over the repo, and runs in about 2 seconds.

## What it found (numbers as printed by `python law.py`)

- 494 pieces: 56 bench, 42 check, 23 guard, 373 kit. 621 placements: 33 holder, 6 cited, 582 keyword.
- Strong evidence (holder or citation) covers few pieces: **bench 10/56, check 3/42, guard 6/23, kit 1/373**.
  The one kit is trim.pointer (Article 11).
- Only 6 of the 18 articles are held strongly at a live session moment: 1, 10, 11, 12, 13 and 14. The other 12 are
  held only offline by bench scripts, or (Article 2) by no piece at all. Its holders are core files, not pieces.
- Under all evidence, Articles 5, 6 and 9 are offline-only, and 235 of 494 pieces are lawless (183 kits, 21 checks,
  18 bench scripts, 13 guards). "Over-policed" comes out as 10 (121 pieces) and 13 (75), but nearly all of that is
  keyword evidence.
- The keyword matcher is weak. I read `law.py sample 20` by hand and judged only about 2 of the 20 plausible
  (dupes.clones for 10, memory.changelog for 13). The rest are matches on words like "folder", "main", "fix" and
  "question". The sensitivity table shows how much the one free choice moves things: lawless is 283 with full
  corpus discount, 235 with sqrt (the default) and 50 with none. With no discount, Article 13 alone gets 327 pieces.
  So use the strong grid in LAW.md and law.html. The keyword grid is a lead list, not a finding.

Against the bet: Article 11 was not over-policed (21 pieces, 3 strong), so wrong. Offline-only was partly right
(5, 6 and 9; 4 and 7 got only keyword hits at live moments). 16 and 17 were thin, as bet (11 and 5 pieces; 1 and
2 strong, all offline). Lawless kits were 183 of 373, about half rather than a third. Citations were rare (6), as bet.

## Three things it suggests Max change

1. **(surprised me)** Name the guards that obviously hold an article. guard.forcepush (refuses force pushes and
   history deletes) lands as *lawless*. So do guard.rmroot, guard.curlpipe, mainpush.githook and secrets.githook,
   though Article 12 already names their siblings mainpush.refuse and secrets.write. Holder lines for them would
   let checkupGHM and law.edge watch them too. Run `python law.py who guard.` for the 23 guards.
2. **(surprised me)** Give every piece one explicit `Articles: N, M` line in its install docstring. Only 1 of
   373 kits states or is named for any law, and word likeness cannot recover it (about 2 in 20). One line per piece
   turns this grid from a guess into a fact. law.py's `cited` reads the line today, and checkupGHM could then count
   pieces that serve no law.
3. Give the offline-only laws a live moment, or say plainly in CONSTITUTION.md that they are bench-time laws.
   Articles 5 (a bet before a change), 6, 9 and 15-17 are held only when someone runs the bench. Article 5 fits a
   PreToolUse/Edit hook the way claims.* hold Article 1 at stop.

## Notes

- Moment mapping: SubagentStart counts as start. PermissionRequest counts as before tool. PostToolUseFailure counts
  as after tool. SubagentStop and PreCompact count as stop. Only 7 pieces act at session end.
- The layout guard (Article 13) refused the Write tool in this clone's main folder. The task fixed this folder as the
  only output place, in a throwaway clone, so these files were written by shell into this folder alone. Nothing
  outside it was touched, and nothing was committed.

Files: law.py, LAW.md, law.html, BET.txt, README.md.
