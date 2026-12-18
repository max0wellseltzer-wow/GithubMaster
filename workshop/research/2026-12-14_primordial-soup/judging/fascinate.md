# Fascinate: the 160 nursery children judged by meaning (2026-12-14)

Judged: nursery/*.md (seed 7, 40), nursery/seed-11, seed-13, seed-14 (40 each). For each child I read the first-line
comment (operator, parents) and the head of the body (about 16 to 25 lines). The bar for a keep: one buildable thing a
Claude session in a repo would use, which GHM (and Deck, which every GHM session runs) does not already have, checked
with `graphify query` / `graphify def` and grep.

## Kept (1)

| file | the buildable thing | what is fascinating | evidence GHM lacks it |
|---|---|---|---|
| nursery/seed-13/20-raphivex.md (deck:lace/drill.py x preset:t20-list-longrun, mediant) | A noise half for `guard.sentinel`: feed every guard hook a few ordinary calls (`git status`, a Read of README.md, `pytest -q`, a small Edit) and name each guard that refuses or blocks one (drill's BREACHED). Run it on demand and in the checkup, so a guard that gets in the way of normal work shows up before a session trips on it. | GHM tests its guards in one direction only. guard.canary and guard.sentinel prove that a guard refuses the bad input, but nothing proves the guard lets good input through. Deck's drill tests both, with the plant (the fault) and the noise (a harmless call next to it). Only the plant half ever reached GHM. | `graphify def drill`: "not found". `graphify query "guard refuses ordinary harmless command false refusal probe"`: no probe node, only single-guard helpers (envdump_refuse's "harmless" helper, guard_forcepush refusal()). `loadout/checks/guard/` holds only guard.canary (bad input refused, workspace unchanged) and guard.sentinel (a fake key fed to every guard). Grepping canary.py for harmless/noise/false-positive finds nothing. The one "ordinary work" probe is a single row in loadout/guards/layout/guard.py:147 for the layout guard only. |

## Looked at and dropped (they read as new, but GHM already has them)

- nursery/23-vexvenlo (anchors x claims.files): built on 2026-12-14. claims_files.py:27 POINTER sends back a `path:N` past the end of the file.
- nursery/12-aritulari, 27-golkaeth (mutation-overfit-guard x assay/doctor): loadout/kits/test/lab/lab.evo has a "holdout that opens once, for breeding presets".
- seed-11/14-tormirin (composition-beats-ancestors x two presets): soupGHM.py:396 keeps a child only when it beats both parents on 80% of the draws.
- nursery/05-arioshra (deck tri.py: mean, rank and an A/A null): Deck's own tool, made for bench results.jsonl. It is not wired into benchGHM, but a session can already run it.
- nursery/02, seed-11/06, seed-13/01, seed-14/02 (prophet x claims.ahead) and 10-phivenkel (census x bigwrite.cap): transcript-replay meters for Max. No session would use them while working.
- seed-13/27-tormivex (deck laws x nap.gap): CLAUDE.md finish rules become checks. Deck's laws brace does this, and GHM's gate.base runs config/checks.txt.
- seed-11/20, seed-13/11 (deck screen): prompt-injection screen, already a Deck brace. seed-11/07 (winlint): GHM has wintrapsGHM.py.

## Drop counts

Drops (159 files): reshuffled text 62 / already in GHM or Deck 65 / nothing a session would use 32. The counts are by file. Many are
the same child born again across seeds (save_ladder x rhythm-sense 4 times, prophet x claims.ahead 4, plant-breeder 5,
ecologist 4, YOUR_TASKS 6, HARNESS_COMPENDIUM 5, constitution 4). Counted once each, the distinct drops are about 105.

Rule used for the reasons: a child with an idea file, a domain skill (plant-breeder, ecologist, network-scientist,
living-prompt, word-sex, ...) or an unnamed child among its parents is "reshuffled text". A child whose body restates
a GHM hook, piece, preset or the constitution, or a Deck module a session uses, is "already in GHM". A child of a Deck
internal for Max (control web/app/phone, store, live link, gateway, kernel, pool, cycle, boot, vault, mods, runner,
archive, meters such as census/prophet/rent/meta/learn/teacher) is "nothing a session would use".
