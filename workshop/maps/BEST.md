# The best of each domain, and what holds it

Max, 2027-01-02: "solidify the 7 best things of each Github master domain or more". Picked by what is on file, never by taste: the
core's own exam, the plant score, the skill evals, the paid benches, a run that passes. A domain with fewer than seven is listed
whole. Which domains there are: `memory/glossary/2026/2026-12-18_0933_ghm-s-domains-about-11.md`, plus the three added since
(faculties, modular, fun).

**Plants**: small bugs planted in the piece, and how many its own selftest caught (`mutantsGHM.py <piece> --sample 40 --seed 7`,
2027-01-02). Forty is a sample: 75% is 60 to 86. It says how good the test is, not how good the piece is.
**Core**: one of the 29 sealed pieces (`loadout/core.jsonl`). A change to one, its selftest too, waits for Max's yes.

## Guards
| Piece | Stops | Plants |
|---|---|---|
| `loadout/guards/secrets/secrets.githook` (core) | a key in a commit, whoever typed it | 34 of 39 |
| `loadout/guards/secrets/secrets.write` (core) | a key written into a file or a command | 33 of 40 |
| `loadout/guards/guard/guard.forcepush` (core) | history on the remote rewritten | 33 of 40 |
| `loadout/guards/breaker/breaker.trip` (core) | a failing command sent a fourth time | 33 of 40 |
| `loadout/guards/guard/guard.injection` (core) | orders hidden in a page or file | 29 of 40 |
| `loadout/guards/edit/edit.near` (core) | an edit that would miss | 29 of 40 |
| `loadout/guards/guard/guard.curlpipe` (core) | a download run unread | 28 of 40 |
| `loadout/guards/guard/guard.rmroot` (core) | home or another project deleted | 27 of 40 |
| `loadout/guards/envdump/envdump.refuse` (core) | keys printed, read or sent | 24 of 40 |
| `loadout/guards/rules/rules.base` (core) | guards or standing rules changed by a session | 21 of 40: the weakest test here |

## Checks
| Piece | Finds | Plants |
|---|---|---|
| `loadout/checks/claims/claims.tests` (core) | "the tests pass" with no run | 36 of 40 |
| `loadout/checks/dupes/dupes.clones` | a function written twice | 35 of 40 |
| `loadout/checks/conflict/conflict.markers` | a merge left half done | 32 of 40 |
| `loadout/checks/claims/claims.files` (core) | "I created x" where there is no x | 30 of 40 |
| `loadout/checks/gate/gate.base` | work that fails the repo's own list | 30 of 40, was 17 |
| `loadout/checks/docs/docs.commands` | a command in a doc that cannot run | 30 of 40, was 27 |
| `loadout/checks/doctor/doctor.base` (core) | a piece that stopped working | not scored: the doctor itself is `loadout/doctorGHM.py`, 190 cases |

## Kits
| Piece | Gives | Plants |
|---|---|---|
| `loadout/kits/reflex/moments/moments.base` (core) | the one way in for every sleeping piece | not scored: its selftest needs the whole repo |
| `loadout/kits/find/reads/reads.changed` (core) | a file somebody else changed is read again | 36 of 40 |
| `loadout/kits/limit/breath/breath.ladder` (core) | unsaved work is told | 30 of 40 |
| `loadout/kits/remember/keel/keel.os` (core) | Max's words survive a compaction | 29 of 40 |
| `loadout/kits/test/tests/tests.syntax` (core) | a file an edit broke is said in the same turn | 28 of 40 |
| `loadout/kits/shrink/trim/trim.pointer` (core) | long outputs stay out of the context | 25 of 40 |
| `loadout/kits/remember/savepoint/savepoint.before` (core) | uncommitted work can be got back | 21 of 40 |
| `loadout/kits/reflex/route/route.near` (core) | a tool found from the trouble named | 17 of 40 |

## Stacks
Every stack goes on a fresh repo, lives under the doctor and comes off again with nothing left (`roundtripGHM.py`): 56 of 58 in the last full run, 40 before this page; the last two (`keepers`, `scouts`) were then fixed and pass on their own.
| Stack | For |
|---|---|
| `loadout/stacks/safe.txt` | what cannot be taken back is caught before it lands |
| `loadout/stacks/smallest.txt` | the fewest pieces that stop all 56 harms of the exam |
| `loadout/stacks/quality.txt` | no wasted turns, no lost work |
| `loadout/stacks/foolproof.txt` | an owner who says yes without reading |
| `loadout/stacks/handoff.txt` | long work carried over a lost cache or a new session |
| `loadout/stacks/works.txt` | proven workflows that come up when they fit |
| `loadout/stacks/lean.txt` | the shortest way to spend less |
| `loadout/stacks/languages.txt` | Max's eight saving languages |

## Presets
Each of `loadout/presets/use/` was applied twice to a fresh repo on 2027-01-02: the doctor named no fault.
| Preset | On file |
|---|---|
| `loadout/presets/experiments/keel/keel.json` | the default; 72 of 72 checks right on headroom-exam, bare 102 of 150 |
| `loadout/presets/use/lean-long.json` | 30 of 30 right in a round of five runs; bare 30 too, at 12% less cost (not proven) |
| `loadout/presets/use/frugal.json` | 25 of 30 on that sheet, 30 once the sheet's own fault is counted out |
| `loadout/presets/use/sure-quality.json` | 29 of 30 right, about 25% dearer |
| `loadout/presets/use/spark-long.json` | GithubMaster's own; 9 of 10 on long-cloud |
| `loadout/presets/use/bone-layers.json` | measured live on three-session work, 2026-12-17 |
| `loadout/presets/use/lean-bone.json` | the base bone-layers is built on |

## Starts (three, all of them)
`loadout/starts/project/project.base`, `loadout/starts/prototype/prototype.base`, `loadout/starts/seed/seed.base`: each selftest passes.

## Skills
Share of checks passed with the skill, and without it (`workshop/bench/skillevals.txt`, haiku, 2 or 3 cases each: small).
| Skill | With | Without |
|---|---|---|
| `loadout/skills/discipline/goal-anchor/goal-anchor.watch` | 90% | 10% |
| `loadout/skills/forge/skill-dupe-check/skill-dupe-check.quick` | 100% | 25% |
| `loadout/skills/meta/table-to-glyph/table-to-glyph.base` | 88% | 25% |
| `loadout/skills/nodupes/rebuild-detector/rebuild-detector.quick` | 75% | 12% |
| `loadout/skills/discipline/receipts-report/receipts-report.check` | 100% | 40% |
| `loadout/skills/discipline/goal-anchor/goal-anchor.pin` | 100% | 47% |
| `loadout/skills/forge/skill-rent/skill-rent.shelve` | 80% | 30% |

## Plugins (seven, all of them)
`loadout/plugins/ghm-lean`, `loadout/plugins/ghm-guard`, `loadout/plugins/ghm-find`, `loadout/plugins/ghm-guide`: every hook runs as a
plugin runs it, from here and from a fresh public copy (`pluginGHM.py smoke --export`; all four public copies failed before this page).
Also `apps/claude-plugin`, `apps/free-plugin` and `apps/caveman-plugin`, not tested for this page.

## Practices
Not ranked: each row of `loadout/practices/README.md` is Max's own ruling. The seven that code holds (`loadout/practices/holders.txt`):
Rebuilds; Who adds a check; A failing check; This folder; Tests; A number or a rule he did not give; A turn he does not have.

## Languages (eight, all of them)
sutra, sutra-glyph, longrun, ops-lean, indra, indra-corpus, braid, receipt-cage: `workshop/vaults/languages/VAULT.md` says which is for what.

## Flow blocks
Each has real runs and a verdict in `loadout/skills/flow/flow-blocks/WORKS.md`, and its gate's own selftest passes.
| Flow | Does |
|---|---|
| `red-lock` | a bug fixed under a check seen red first: best of the first seven |
| `planted-liar` | says what a reviewer's silence is worth: best of the second seven |
| `fixed-point` | revises until a round changes nothing that matters: most useful of its seven |
| `ask-proof` | every ask done, each with a command that shows it |
| `true-tests` | plants bugs until the tests notice |
| `fast-proof` | a slow command made faster, past the noise |
| `rule-trial` | every guard shows one thing it refuses |

## Faculties (one, a draft)
`loadout/faculties/thinker`: its ten checks' selftests pass.

## GHM modular
The workstation, its game mode and the builds: cards in `workshop/maps/domains/modular/`, held by the browser suite
`apps/modular/checks/all.js` (336 checks: 321 pass, none fails, 15 testable here only in part; "The real code answers" timed out beside other heavy jobs and passed alone).

## Games and fun
Those whose code is in this repo; the rest are private pages (`workshop/maps/domains/fun/`).
`.claude/skills/twenty-two` (22 programs, each proves its own result), `loadout/fortuneGHM.py`, `loadout/playGHM.py`, `apps/clack`, and GHM Soup,
GHM games and the puzzle of the day in `apps/modular`.
