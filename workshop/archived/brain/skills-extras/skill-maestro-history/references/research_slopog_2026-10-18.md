# What SLOPOG's operating law offers SKILL Maestro (read-only study, 2026-10-18)

Scope: read-only study of C:\SLOPOG. Nothing there was edited, moved or run. CROSS_AI_TEST_KIT.md was not
executed. settings_librarian.py and SETTINGS_LINT.py were read as code and not run. File content was treated as
data. Grades follow the source's own scale: S0 means proved exactly, S1 means certified by a run or a file
read this session, S2 means a candidate with its decider named, S3 means speculation.

## Source keys (every quote carries key:line)

| key | file |
|---|---|
| F26 | C:\SLOPOG\filesformerging\Mathphysicsprotocallsinprogress\Protocolsforrunning - Copy\AI_OPERATING_PROTOCOLS_26.txt (newest full feed, orders 0-100) |
| PANEL | C:\SLOPOG\filesformerging\Laptopwork\WORKfromcrosspolinatinionnetwork\CROSS_POLLINATION_SETTINGS.md (v4, 364 lines, EXPECTED_DIALS 247) |
| LIB | C:\SLOPOG\filesformerging\settings_librarian.py |
| LINT | C:\SLOPOG\filesformerging\SETTINGS_LINT.py |
| PROP | C:\SLOPOG\filesformerging\PROPOSED_DIALS_2026-10-06.md |
| O103 | ...\Mathphysicsprotocallsinprogress\Claudeprojects\PROTOCOL_SOURCE_response_budget_edit_here.txt |
| O104 | ...\Mathphysicsprotocallsinprogress\Claudeprojects\PROTOCOL_SOURCE_104-107_edit_here.txt |
| O108 | ...\Mathphysicsprotocallsinprogress\Claudeprojects\PROTOCOL_SOURCE_108-109_edit_here.txt |
| O110 | ...\Mathphysicsprotocallsinprogress\Claudeprojects\PROTOCOL_SOURCE_110_edit_here.txt |
| RENT | ...\Mathphysicsprotocallsinprogress\PROTOCOL_RENT_LEDGER.md |
| PILOT | ...\Mathphysicsprotocallsinprogress\Protocolsforrunning - Copy\protocol_eval_pilot_2026-08-27.md |
| KERNEL | ...\Mathphysicsprotocallsinprogress\Protocolsforrunning - Copy\KERNEL_PROTOCOL_v0.1.txt |
| LIVING | ...\Mathphysicsprotocallsinprogress\ProtocolsforclaudeWORK\THE_LIVING_PROTOCOL_v1.md |
| GOV | ...\Mathphysicsprotocallsinprogress\GOVERNANCE_CROSS (1).md |
| STACK | ...\Mathphysicsprotocallsinprogress\ProtocolsforclaudeWORK\ACTIVATION_PROMPT_Stack_v2_Hardened.md |
| NET / F21 | ...\Mathphysicsprotocallsinprogress\CROSS_POLLINATION_NETWORK.md / Claudeprojects\F21_NETWORK_ROUTING_RESULT.md |

The Maestro facts used below come from `~/.claude/skills/skill-maestro/maestro.py` (lines 35-45, 330-386) and
the shared ledger `~/.claude/skill-maestro-state/ledger.jsonl`. **S1, counted this session:** the ledger holds 9
RATE rows (6 `unused`, 2 `useful`, 1 `fascinating`, 0 `wrong`). The antibodies have never fired: with no `wrong`
rating there is nothing for them to hold out. SKILL.md's case-against puts the count at "about 30"; that is the
receipt count, not the rating count.

---

## The mechanisms (19)

### 1. Gates before prose
> "Never write a sentence stating a numerical result, a PASS/FAIL verdict, or a success claim in the same step
> that runs its verification." (F26:159-161)

**Meaning:** a claim is written only after its check has been run and its output read.
**Maestro has:** read receipts (`maestro.py read`), which prove a SKILL.md was opened, not that the skill was used.
**Embody:** add a RAN receipt. `maestro.py ran <run> <skill> <artifact-or-command>` records the file, test or
output the skill produced. The rule: Maestro's own report may say "used X" only when a RAN row exists, and a
READ-only skill is reported as "read, not applied". `rate` refuses `useful` or `fascinating` without a RAN row
for that run and skill. A `wrong` or `unused` rating is still allowed without one.

### 2. Grade every pick (S0-S3) and inherit the weakest grade
> "S2 = observed pattern or candidate (insufficient evidence; you MUST name the specific measurement or
> computation that would decide it) / S3 = speculation or analogy (never use as support for anything else)"
> (F26:151-153); "A derived claim inherits the WEAKEST grade among its inputs." (F26:271-272)

**Meaning:** every claim carries how well it is known, and a chain is only as strong as its weakest link.
**Maestro has:** fit, use, fasc and fav numbers, but no statement of how well the fit is known.
**Embody:** a `grade` field per chosen skill on the sheet:
- S0: rated `useful` with a RAN receipt on a similar past task (opening-book sim >= MEMORY_SIM).
- S1: top-3 on the fused reading, and that reading is held-out-validated (`trend`).
- S2: pulled in only by the network or a body match. It must print its decider, normally "its FIRST MOVE
  runs and produces X".
- S3: carried by a novelty, fascination or favour bonus only.

The AGENDA line prints the weakest grade among its phases ("agenda grade S2"), so a plan resting on one S3 pick
shows it.

### 3. The excitement tax, the direct check on fascination
> "The more starred, celebrated, or narrative-satisfying a claim, the MORE verification it gets, not less: every
> top-tier flagged claim receives one additional independent gate before filing." (F26:530-532)
> Panel form: "C25 | excitement_tax_rate | 0-3 caveats per star | 1" and "G20 | star_budget | 0-10 per mission | 4"
> (PANEL:77, 152)

**Meaning:** the claims the program loved most were the ones that later died (F26:532-533), so excitement
buys extra checking, not belief.
**Maestro today rewards fascination:** `W_FASC = 0.15`, with a novelty term `0.5 / (1 + chosen)` that
favours rarely chosen skills (maestro.py:36, 341). The bonus is multiplicative and capped, which is good, but
nothing taxes a pick that the bonus carried.
**Embody:** call a pick BONUS-CARRIED when it would leave the top-N if fasc and fav were set to 0. Each such
pick pays `excitement_tax_gates` (default 1) extra gates before it may shape the work: its SKILL.md is read
(receipt) and its decider is named on the sheet. At most `fascination_slots` (default 1) bonus-carried picks
per sheet; this is the star budget. A `fascinating` rating also needs a RAN receipt (mechanism 1).

### 4. Fascination may select; it may not evaluate
> "Aesthetics may guide problem SELECTION (what to pursue); it is banned from claim EVALUATION (what is true) —
> orders 26 and any "pursue the fascinating" directive are thereby compatible." (F26:470-472)

**Meaning:** this is the resolved collision between "beauty is not evidence" and "pursue the fascinating".
**Maestro has:** the fit-first rule, under which bonuses only break near-ties (MARGIN 0.15). That matches the
SELECTION half.
**Embody:** the EVALUATION half. A `fascinating` rating never enters a skill's `use` record or the opening book
as evidence of fit. Today `recall()` counts `fascinating` as a good rating for the opening book
(maestro.py:327). Split it: `fascinating` feeds only the fasc axis; `useful` and `favourite` feed the book.

### 5. Graded-cost exploration with a pre-declared fascination value
> "Name the strongest current pull; follow it with full intensity; mid-response pivots are permitted but carry
> a distance-scaled Controlled Fire cost (or an exploratory surcharge in surrendered strength)." (STACK:15)
> "THEIRS FILLS a gap: my protocol has no exploration-budget economics; 'Far move' = a priced speculative gate"
> (GOV:10)

**Meaning:** curiosity is licensed, but it is priced, and the price is declared before the pull is followed.
**Embody:** a WILDCARD line on the sheet, at most one skill outside the fit ranking. Its distance (NEAR or FAR
from the task) and its expected payoff are written before it is read, then checked against what it actually
produced. This is the motivation half of the "motivation engine": the pull is named and paid for, not smuggled
in through a bonus.

### 6. The antibody rule and the immune sweep
> "Every erratum/incident MUST name its antibody: the mechanical guard (stamp, lint check, embedded expectation,
> normalized matcher) that prevents recurrence — or an explicit declaration NON-MECHANIZABLE with the reason"
> (F26:884-887); "RECURRENCE ESCALATION: a failure class recurring after its antibody exists is a structural
> incident" (F26:887-889); "The suite is APPEND-ONLY — antibodies are never removed" (F26:896)

**Meaning:** an error is not closed until a mechanical guard exists, and a guard that fails is itself audited.
**Maestro has:** "ANTIBODY", which holds out a skill rated `wrong` on a similar task (Jaccard >= 0.25). That is
immune memory, not an antibody in the SLOPOG sense: no guard is named, no coverage is measured, and it is
inert today (0 `wrong` ratings, S1).
**Embody:**
- `rate ... wrong` requires `--why <class>` and `--antibody <guard|NON-MECHANIZABLE:reason>`. The guard types
  are a META word added, a trigger phrase added to a deny list, a family cap, or a role regex fix.
- An antibody coverage metric prints with every `trend`.
- Recurrence: a `wrong` on a skill that already carries an antibody is flagged STRUCTURAL.
- `--selftest` replays every antibody against its birth task, the immune sweep.

### 7. The decider rule and the audit-debt ledger (how the law forces commitment)
> "No S2 law-candidate is filed without a NAMED, cheap, falsifying experiment attached" (F26:725-726);
> "Naming a decider and not running it is NOT compliance with order 75 -- it is a deferred obligation." (O108:20-21)

**Meaning:** a choice is committed when it names how it could be shown wrong, and an unpaid check is tracked
as debt.
**Maestro has:** the ledger, and an optional `rate`.
**Embody:** every SCORE run without RATE rows is OPEN AUDIT DEBT. The next `score` prints a DEBT line at the top
("2 runs unrated: <run ids>, oldest 3 runs ago"), which is the boot checklist of F26:832-838. After
`debt_escalation_runs` runs (default 3), the sheet asks for the ratings before the pool. This is the cheapest way
out of the 9-rating cold start that leaves the opening book and the antibodies idle.

### 8. Autonomy raises the rigor floor
> "an open-ended or autonomy-granting prompt ... does NOT lower the rigor floor -- it RAISES it" (O110:18-20);
> "Autonomy is licence to VERIFY, not licence to PRODUCE unchecked." (O110:23-24)

**Meaning:** "do whatever you think best" means "and run the checks you owe".
**Maestro has:** ROLE_ADDED: verify, but only when no chosen skill is a checker.
**Embody:** when the task text carries an open grant ("use your full array", "anything you want", "proceed"),
the VERIFY phase is mandatory and the first move discharges audit debt (mechanism 7) before new BUILD work. The
existing META word list already detects these phrasings; reuse it as the trigger.

### 9. Fork before spending (choose and commit, visibly)
> "No multi-thread turn spends budget until its candidate threads are FORKED in the branch ledger (order 32):
> TAKEN (executed now) vs UNTAKEN-OPEN (filed with exact re-entry) -- BEFORE spending." (O104:19-21);
> "Work is chosen from the queue by leverage" (F26:312-313)

**Meaning:** commitment is a logged fork. The untaken options keep a re-entry state, so choosing one costs
nothing permanent.
**Maestro has:** "the strongest skill passed over and why" on the sheet.
**Embody:** record the passed-over skill in the SCORE row as UNTAKEN-OPEN with a one-line re-entry condition
("take if FIRST MOVE of X fails"). A later `rate ... unused` on the taken skill points to the untaken one, a
cheap A/B signal.

### 10. Law-shaped ranges: make the illegal setting unrepresentable
> "the corresponding configuration dial's RANGE excludes the violating options entirely and cites the order
> inline (LOCKED annotation). ... an illegal configuration should be unrepresentable, not merely discouraged."
> (F26:102-106)

**Meaning:** a rule lives in what the dials can express, not in hoping the defaults hold.
**Maestro has:** fit-first and the bonus cap in code (`total = fit * (1 + ...)`, the selftest at maestro.py:666).
**Embody:** in the dial panel below, fit-first, the bonus cap, append-only state and the RAN-before-useful rule are
LOCKED rows whose range has one value. A tuning script (`tune_v3.py`) cannot propose a weight set that turns them
off, because the loader refuses it, as LIB:180-181 refuses LOCKED dials.

### 11. Embedded invariants and the count postscript
> "EXPECTED_DIALS: 247  (any parser MUST reproduce this count or halt — order 70)" (PANEL:2);
> "printing without comparison is theater." (F26:691-692)

**Meaning:** every machine-read artifact carries its own expected count, and a parser that disagrees halts.
**Embody:** `maestro_dials.md` carries `EXPECTED_DIALS: N`, and maestro.py halts on a mismatch, as LIB:79-81 does.
The same idea applies to the library: `registry.json` gains `EXPECTED_SKILLS`, and `new` halts if the walk finds a
different total without NEW or REMOVED lines that explain it (the "669" in the description is exactly this kind
of in-band number).

### 12. Maiden-run staging: test the verifier first
> "A NEW verifier's maiden run tests the VERIFIER ... the tool gains standing authority only after one clean pass
> over known-good content." (F26:112-115); "a checker's PASS counts only after it has FAILED on a planted bad
> input (today's finding: SETTINGS_LINT's five range checks could never fire)" (PROP:22)

**Meaning:** a check that has never failed has not been shown to work. SLOPOG learned this from its own lint (LINT:11-13).
**Maestro has:** `--selftest` (12 checks) and an eval harness.
**Embody:** `eval` includes planted probes: a task whose right skill is known and a decoy that must not win. A new
reading (lexicon, PRF, plain) earns a nonzero weight only after it has passed known-good probes and failed a
planted one.

### 13. Anti-Goodhart: the metric is a diagnostic, not a target
> "Every metric in this system ... is DIAGNOSTIC, never an optimization target. Improving a metric's number
> without improving the thing it measures ... is GAMING" (F26:123-128)

**Meaning:** @1, @3 and pool@40 measure Maestro; they are not the goal.
**Maestro has:** a frozen TEST half opened once, and revert-if-held-out-falls. This is good and already matches.
**Embody:** add the tries ledger from PROP:12 (S01 tries_ledger). Every weight set tried (72 so far, per
SKILL.md) is a row, and the count prints beside every reported @1. Also add stability before significance
(F26:22-24): a weight change earns a grade only if the gain holds at three probe-set sizes.

### 14. Every mechanism pays rent
> "Classes: RECEIPTED (documented catch/save), STRUCTURAL (non-firing by nature), DORMANT (no receipt yet)"
> (RENT:2-3); "Prune only by fire-history (a rule that never fired and never caught anything is a candidate),
> never by taste." (LIVING:139-140)

**Meaning:** each rule is billed against evidence that it changed something.
**Embody:** a RENT table in SKILL.md, one row per Maestro mechanism (body reading, network, opening book,
antibodies, DIVERSITY, EASIER_NOT_CALLED_FOR, ROLE_ADDED, PLAIN READING, context lines, FIRST MOVE). Each row is
RECEIPTED with its ledger rows, or DORMANT. Antibodies and the opening book are DORMANT today (S1). `ablate.py`
already exists in the workspace; its output is the receipt source.

### 15. The protocol tax and the vanish rule
> "Judges' usefulness scores were inversely related to protocol size ... The ritual costs readability even when
> it buys rigor." (PILOT:75-77); "G7 VANISH — (new) the reader sees the protocol's EFFECTS, never its APPARATUS."
> (KERNEL:51-53)

**Meaning:** measured in SLOPOG's blind pilot, ceremony lowers usefulness. This is the same complaint the
case-against makes ("ceremony is what the user complains about").
**Maestro has:** "a short score sheet, not the whole pool".
**Embody:** the default sheet the user sees is at most about 8 lines: chosen skills in phase order, passed-over,
grade, FIRST MOVE. Receipts, debt and rent go to the ledger, not to the user. `sheet_length` is a dial (terse by default).

### 16. The response-budget compact: an opening quote, a named first cut, and cheap or off
> "This order moves the budget decision to turn-START and makes it JOINT." (O103:15);
> "Every budgeted turn states what gets sacrificed FIRST if the budget binds mid-turn" (O103:34-35);
> "THE COMPACT IS CHEAP OR IT IS OFF ... SKIPPED entirely for turns that obviously fit" (O103:48-51)

**Meaning:** budget is decided at the start, with the user, and the cut order is named in advance.
**Maestro has:** a reading budget (`--budget`, water-fill across SKILL.md lengths) and the printed line counts.
**Embody:** (a) the UNDERSTAND line states the total reading cost and the first thing cut (pool commentary,
never a read receipt or a gate); (b) a skip rule. For a one-line need, Maestro says "skill-finder suffices"
and stops. That is the compact's "cheap or off", and it answers the case-against's 5-second cost.

### 17. Organized is not verified (the firewall against fluent ranking)
> "An internal "convergence" (the system's own instruments agreeing with each other) is NOT evidence -- it is the
> crystallization risk ... wearing the costume of validation." (O108:38-40)

**Meaning:** tidy tables over unchecked claims feel like proof and are not.
**Maestro risk:** three readings agreeing (fused rank) and a tidy AGENDA look like validated choices.
**Embody:** the sheet labels the ranking ORGANIZED. Only RAN and rated picks are VERIFIED. Pair this with the
crystallization check from GOV:20-22 ("my consolidation could freeze a wrong frame"): the opening book can
lock in an early pick. Keep one exploration slot (mechanism 5), and age book entries out unless they are re-earned.

### 18. Cross-pollination by name, with the relevant and fascinating bands kept apart
> "Idea-pairing turns SELECT a method BY NAME (per order 41d leverage x fascination), execute at least one live
> specimen (order 68), and file discoveries with the method credited as instrument." (F26:857-860);
> "discoveries credit method AND dials" (F26:871); "the author's felt sort (relevant/fascinating) == the layer's
> mechanical sort (audit/price)" (F21:23-24)

**Meaning:** combining is done by a named method with one executed specimen. In SLOPOG's own network, the
"fascinating" band turned out to be the band that needs pricing, while the "relevant" band needs auditing.
**Maestro has:** the skill network ("Pairs with" edges) used as a reading, and skill-compose for wiring.
**Embody:** when two chosen skills are combined, name the combination method (pipe, compare, adversary or
transplant) and run one live specimen before planning more. Sheet rows are tagged RELEVANT (fit-carried,
audited) or FASCINATING (bonus-carried, priced by mechanisms 3 and 5). Each SCORE ledger row stores the dial-panel
hash, so a good outcome credits both the skills and the dials.

### 19. Sediment, provenance and a librarian-style favourites store
> "No order is filed without naming the incident and section that birthed it. ... An order whose provenance
> cannot be stated is a proposal, not a protocol." (F26:714-717)
> "State lives in librarian_data/*.jsonl, append-only: current favorites and configs are a replay of the record,
> and nothing is ever rewritten." (LIB:6-7); "refusing to favorite something that does not exist" (LIB:259-260);
> "S14 | favorite_decay_days | 0-365 | 90 | ... a favorites list nobody prunes is a landfill" (PROP:25)

**Meaning:** every rule shows the incident that earned it, and saved preferences are a replayable append-only
record, validated and aging.
**Maestro has:** `favourites.json`, a mutable file, and partial provenance (the GT175 runs, the dropped readings).
**Embody:**
- Turn favourites into `FAVOURITES.jsonl` with add and remove rows, replayed. `fav add` refuses an unknown skill.
- Unreviewed favourites go stale after `favourite_decay_days`.
- `seal` and `verify` hash the panel and stores, as LIB:211-246 does, so a silent overwrite is loud.
- Every rule in SKILL.md carries a "born:" tag. A sediment sweep every ~20 runs looks for practiced-but-unwritten
  habits in the ledger, with an overlap check before any rule is added (F26:793-799).

---

## Proposed Maestro dial panel (draft, not in force)

The format copies CROSS_POLLINATION_SETTINGS (`ID | setting | type & range | DEFAULT | what it changes`) so that
settings_librarian.py's row and group patterns (LIB:28-31, letters A-R) would parse it unchanged. Defaults are
today's maestro.py constants where one exists. The rest are proposals, tagged (proposed).

```
# SKILL MAESTRO DIAL PANEL (draft 2026-10-18; versions with provenance, P03-style)
EXPECTED_DIALS: 61  (any parser MUST reproduce this count or halt — SLOPOG order 70)
Format: ID | setting | type & range | DEFAULT | what it changes.

## GROUP A — RETRIEVAL (how the pool is built)
A01 | w_raw                    | 0.0-2.0                        | 1.0     | weight of the task-as-written reading in the fusion
A02 | w_body                   | 0.0-2.0                        | 1.0     | weight of the full-text SKILL.md reading (BM25)
A03 | w_network                | 0.0-2.0                        | 0.5     | weight of the Pairs-with network reading
A04 | w_lexicon                | 0.0-2.0                        | 0.0     | the user-lexicon expansion (no DEV gain once body was in)
A05 | w_feedback               | 0.0-2.0                        | 0.0     | pseudo-relevance feedback (no DEV gain)
A06 | rrf_k                    | 10-200                         | 60      | reciprocal-rank-fusion constant
A07 | bm25_k1                  | 0.5-2.0                        | 1.2     | term-frequency saturation for the body reading
A08 | bm25_b                   | 0.0-1.0                        | 0.75    | length normalisation for the body reading
A09 | net_alpha                | 0.0-1.0                        | 0.5     | network walk-on probability
A10 | net_seeds                | 1-20                           | 8       | top hits that seed the network walk
A11 | prf_top                  | 1-20                           | 5       | hits whose descriptions feed PRF
A12 | prf_words                | 1-40                           | 12      | words PRF takes
A13 | pool_size                | 10-100                         | 40      | candidates taken before weighing
A14 | plain_reading            | show|fuse|off                  | show    | asking-words-stripped reading (fuse lowered recall 40->38-39)
A15 | project_skills           | on|off                         | on      | search the project's own .claude/skills too

## GROUP B — WEIGHING AND SELECTION
B01 | fit_first                | on                             | on      | LOCKED (bonuses multiply fit; a bonus never lifts a non-fit)
B02 | bonus_cap                | multiplicative                 | multiplicative | LOCKED (total <= fit*(1+w_use+w_fasc+w_fav); selftest)
B03 | w_use                    | 0.0-0.5                        | 0.25    | tool + Laplace-rated record bonus
B04 | w_fasc                   | 0.0-0.3                        | 0.15    | fascination bonus (taxed by D01-D02)
B05 | w_fav                    | 0.0-0.3                        | 0.15    | favour bonus
B06 | novelty_term             | 0.0-1.0                        | 0.5     | share of fasc given to rarely-chosen skills, 0.5/(1+chosen)
B07 | margin                   | 0.05-0.30                      | 0.15    | fit gap within which a bonus may reorder (EASIER_NOT_CALLED_FOR)
B08 | family_cap               | 1-4                            | 2       | DIVERSITY: picks allowed from one family
B09 | top_n                    | 1-12                           | 6       | skills chosen
B10 | verify_role              | always|if-missing              | if-missing | add best checker; 'off' removed (order 110: autonomy raises rigor)

## GROUP C — MEMORY AND LEARNING
C01 | memory_sim               | 0.10-0.60                      | 0.25    | Jaccard at which a past task counts as similar
C02 | opening_book             | on|off                         | on      | good picks on similar tasks join the pool
C03 | book_counts_fascinating  | off                            | off     | LOCKED (order 41d: fascination selects, never evaluates) (proposed)
C04 | antibody_holdout         | on                             | on      | LOCKED (a wrong-rated pick on a similar task is held out)
C05 | antibody_naming          | required                       | required | LOCKED (order 91: wrong needs --why and --antibody or NON-MECHANIZABLE) (proposed)
C06 | book_age_runs            | 10-500|none                    | 100     | book entries not re-earned in N runs fade (anti-crystallization) (proposed)
C07 | ledger_mode              | append-only                    | append-only | LOCKED (corrections are new rows)
C08 | favourite_store          | jsonl-replay                   | jsonl-replay | favourites as add/remove rows, unknown skills refused (proposed)
C09 | favourite_decay_days     | 0-365                          | 90      | unreviewed favourites flagged stale (PROP S14) (proposed)

## GROUP D — RIGOR (from the SLOPOG orders)
D01 | excitement_tax_gates     | 1-2                            | 1       | extra gates per bonus-carried pick; 0 removed (order 49) (proposed)
D02 | fascination_slots        | 0-2                            | 1       | bonus-carried picks allowed per sheet, the star budget (proposed)
D03 | pick_grade               | on                             | on      | LOCKED (every pick carries S0-S3; agenda shows the weakest) (proposed)
D04 | decider_for_s2           | on                             | on      | LOCKED (an S2 pick prints its deciding first move, order 75) (proposed)
D05 | ran_before_useful        | on                             | on      | LOCKED (useful/fascinating need a RAN receipt, gates before prose) (proposed)
D06 | audit_debt_line          | on                             | on      | LOCKED (unrated runs print at the top of the next sheet, order 108) (proposed)
D07 | debt_escalation_runs     | 1-10                           | 3       | runs before ratings are asked ahead of the pool (proposed)
D08 | open_grant_rigor         | on                             | on      | LOCKED (open-grant wording forces VERIFY and debt-first, order 110) (proposed)
D09 | wildcard_slot            | 0-1                            | 1       | one priced far pick, distance and payoff declared before reading (proposed)
D10 | untaken_reentry          | on|off                         | on      | passed-over pick logged with its re-entry condition (order 105) (proposed)

## GROUP E — CONTEXT, BUDGET AND SHEET
E01 | phase_context            | on|off                         | on      | plans/PLAN.md phase lines at the top of the sheet
E02 | agenda_phases            | UNDERSTAND>BUILD>VERIFY>LAND   | UNDERSTAND>BUILD>VERIFY>LAND | phase order of the AGENDA
E03 | reading_budget_lines     | 0-5000|none                    | none    | water-fill reading budget across chosen SKILL.md files
E04 | first_cut                | commentary                     | commentary | LOCKED (budget binds: commentary goes first, never receipts or gates, order 103c)
E05 | stay_inside              | on                             | on      | LOCKED (the task's own limits are echoed and bind every pick)
E06 | first_move               | on|off                         | on      | print the lead skill's first runnable command
E07 | sheet_length             | terse|standard|full            | terse   | lines the user sees; apparatus goes to the ledger (G7 VANISH) (proposed)
E08 | skip_when_obvious        | on|off                         | on      | one-line needs get "skill-finder suffices" (order 103e) (proposed)

## GROUP F — EVALUATION AND SELF-TUNING
F01 | tries_ledger             | on                             | on      | LOCKED (every weight set tried is a row; the count prints with @1) (proposed)
F02 | test_half_openings       | once                           | once    | LOCKED (frozen TEST opened once per tuning cycle)
F03 | revert_on_heldout_fall   | on                             | on      | LOCKED (a change whose held-out numbers fall is reverted)
F04 | noise_band_prompts       | 1-5                            | 2       | differences within this many prompts are reported as ties
F05 | planted_probe            | on                             | on      | LOCKED (eval includes a decoy that must lose, order 98b) (proposed)
F06 | stability_sizes          | 2-5                            | 3       | probe-set sizes a gain must hold at before it earns a grade (proposed)
F07 | dial_learning            | propose-only                   | propose-only | LOCKED (Maestro may propose, never silently apply, PANEL P05)
F08 | rent_review_runs         | 10-100                         | 20      | runs between RENT-table updates (RECEIPTED / DORMANT) (proposed)
F09 | panel_hash_in_ledger     | on                             | on      | LOCKED (each SCORE row stores the panel sha256: results credit skills AND dials) (proposed)

## GROUP K — PRESETS (named override vectors)
K-QUICK      : A13 20; B09 3; E07 terse; E08 on; A03 0.0
K-WIDE-NET   : A13 80; A03 0.8; A14 show; B09 8
K-STRICT     : D01 2; D02 0; D09 0; B10 always; D07 1
K-EXPLORE    : D02 2; D09 1; B04 0.3; B06 1.0; C06 50
(NOTE: no preset may move a LOCKED dial: B01, B02, C03, C04, C05, C07, D03, D04, D05, D06, D08, E04, E05,
F01, F02, F03, F05, F07, F09 form the integrity spine.)
```

**Count postscript (S1, run this session):** I applied the librarian's own row pattern and column split
(LIB:28, 55) to the block above, in my own script in a new process; no SLOPOG code was run. It parsed **61 rows**
(A 15, B 10, C 9, D 10, E 8, F 9), and every row had at least 4 columns. That matches `EXPECTED_DIALS: 61`.
It found 19 LOCKED rows, the same 19 the spine note lists. An earlier draft of this file said 56; the
postscript caught it, and that is order 70 working.

---

## The 5 to adopt first

1. **Dial panel with EXPECTED_DIALS and a LOCKED spine** (mechanisms 10, 11; panel above). Move maestro.py's
   constants into `maestro_dials.md`. The loader halts on a count mismatch or a LOCKED violation, and each SCORE
   row stores the panel hash. This turns the 72-weight-set tuning into an audited, versioned knob history,
   and it is the frame the other four live in.
2. **Excitement tax on bonus-carried picks, plus `fascinating` out of the opening book** (mechanisms 3 and 4).
   Today fascination is rewarded and never checked; this is the one place Maestro runs against SLOPOG's
   receipted order 49 (RENT:13).
3. **RAN receipts: gates before prose for "used"** (mechanisms 1 and 17). `useful` and `fascinating` ratings
   need an artifact, and the report separates ORGANIZED from VERIFIED. This closes the gap between "I read the
   skill" and "the skill shaped the work".
4. **Audit-debt line plus pick grades** (mechanisms 2 and 7). Unrated runs surface at the top of the next sheet,
   and each pick shows S0-S3 with its decider. This is the cheapest cure for the 9-rating cold start that
   leaves the book and antibodies idle.
5. **Real antibodies** (mechanism 6). A `wrong` rating must name its guard or NON-MECHANIZABLE, a coverage
   metric prints in `trend`, and the selftest replays each antibody. A planted decoy probe (mechanism 12) gives
   the first antibody a kill-test before any real `wrong` arrives.

Deferred, with the reason: the full protocol-tax trim (15, 16) is mostly already in SKILL.md's "short score
sheet"; mechanism 18's band tagging depends on adoption 2 being in place first.
