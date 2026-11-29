# SKILL Maestro dial panel

Format from Max's CROSS_POLLINATION_SETTINGS panels (SLOPOG): one dial per row, the header count is normative
(the loader halts if the rows do not number EXPECTED_DIALS), and LOCKED dials are the integrity spine: the loader
refuses a LOCKED dial whose value differs from the value maestro.py was tested with. Every score writes this
panel's sha256 into its ledger row, so a sheet can always be traced to the settings that made it. Change an
unlocked dial here, run `maestro.py eval`, and keep the change only if the held-out numbers do not fall.

EXPECTED_DIALS: 27

| id | dial | value | locked | meaning |
|---|---|---|---|---|
| M01 | margin | 0.15 | yes | a bonus may lift a skill only over one whose fit is within this (fit-first) |
| M02 | pool | 40 | no | candidates handed to the judge |
| M03 | w_use | 0.25 | no | usefulness bonus weight (multiplies fit) |
| M04 | w_fasc | 0.15 | no | fascination bonus weight (multiplies fit; taxed by M14) |
| M05 | w_fav | 0.15 | no | favour bonus weight (multiplies fit) |
| M06 | rrf_k | 60 | no | reciprocal rank fusion constant |
| M07 | weight_raw | 1.0 | no | fusion weight of the task as written |
| M08 | weight_body | 1.0 | no | fusion weight of the full-text (BM25) reading |
| M09 | weight_network | 0.5 | no | fusion weight of the Pairs-with network reading |
| M10 | weight_intents | 0.0 | no | fusion weight of the synthetic-query reading (doc2query) |
| M11 | memory_sim | 0.25 | no | word-Jaccard at which a past rated task counts as similar |
| M12 | family_cap | 2 | no | a third skill of one family yields to a near-tie from another |
| M13 | book_ratings | useful | yes | ratings that count as evidence for the opening book (fascination never does: SLOPOG excitement tax) |
| M14 | fascination_picks_max | 1 | yes | at most this many picks per sheet may owe their place to the fascination or favour bonus; each is marked and needs one extra check |
| M15 | rate_needs_read | yes | yes | a useful/fascinating/favourite rating is refused unless the skill's SKILL.md was read in that run |
| M16 | debt_shown | yes | yes | earlier runs with chosen but unrated skills are printed at the top of the next sheet |
| M17 | ranking_label | ORGANIZED | yes | the ranking is labelled ORGANIZED, not VERIFIED, until a skill is read and rated (SLOPOG order 106) |
| M18 | bonuses_capped | yes | yes | bonuses multiply fit and are capped; ease never earns points |
| M19 | weight_concept | 2.0 | no | fusion weight of the concept reading (only when --concepts is given; fixed before E35) |
| M20 | concept_pull | 2 | no | each concept's best N mechanism matches join the pool even with no shared task word |
| M21 | wonder_k | 3 | no | far-family concept matches shown in WONDER; each must be run on the subject before it counts |
| M22 | need_floor | 0.35 | no | a concept whose best mechanism match is below this is listed as NEEDED (a skill-foundry seed) |
| M24 | cover_max | 3 | no | an operation concept none of whose best matches was chosen gets its best one added (COVER), at most this many |
| M25 | spark_k | 3 | no | creative operators (combine, analogize, vary, explore, coin, evolve, reframe) shown on every sheet as SPARK |
| M26 | two_ballots | yes | no | with concepts, picks alternate between a words ballot and a meaning ballot instead of one fused vote |
| M27 | demote_lexical | yes | no | on the meaning ballot, skills that read words not meaning (cards/lexical.json) wait behind the rest |
| M23 | think_first | yes | yes | a sheet scored without concepts opens with THINK FIRST: restate the task as operations and analogies |
