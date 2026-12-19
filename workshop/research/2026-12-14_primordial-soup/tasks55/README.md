# 55 fascinating tasks (2026-12-14)

Max: "do 55 fascinating tasks that interest you beyond objective measure", then "increase quality, accuracy and
intelligence". Five bands of 11, run at once; each entry gives the command and the number, marked DONE, FOUND
or FIXED. Code changes went into existing pieces (red selftest first, then green); nothing new was installed.

| Band | File | Shipped into GithubMaster |
|---|---|---|
| Soup engines | `soup.md` | matter.py: census entropy, per-generation kill count, per-seed nursery, pantry-count fix |
| Bench & proof | `bench.md` | mutantsGHM: no-op canary, Wilson 95% interval on every share; 3 weak selftests strengthened |
| Find & remember | `find.md` | recall.absent, reads.hash, recall.dupe (NCD), recall.leitner, index.vocab, recent.files, entropy.zlib |
| Watch, checks, guards | `watch.md` | watch.churn `reedited()` shared with watch.retro; layout guard names itself when it refuses |
| Wonders (laws from the wide world) | `wonders.md`, `wonders.py` | measurements only; `python -B wonders.py` reprints every number |

The bands checked each other. Band 4 added a relative-churn column (Nagappan & Ball 2005) to watch.churn; band 5
measured it on GithubMaster's held-out history at AUC 0.30, a reversed signal (dividing by size flips size, and
size alone ranks best at 0.83). The column was taken out before any commit.

Then three judges ran on all of it (`../judging/`, the saved workflow's Fascinate and Kill stages, by hand). What
they changed: the streak gene predicts that a file is EDITED again (about 7x held out), not that it is fixed (a fix
among those re-edits is only 1.35x likelier); "8 of 8 soups" is one history under 8 seeds, not 8 histories; the
16x in wonders 10 uses a different base population (8.7x like for like) and an outcome that is not a fix. See
`../judging/README.md`.
