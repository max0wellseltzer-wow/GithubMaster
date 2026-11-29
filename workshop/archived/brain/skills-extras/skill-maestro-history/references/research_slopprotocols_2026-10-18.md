# SLOPprotocols -> SKILL Maestro: mechanisms worth embodying (2026-10-18)

Read-only study of C:\SLOPprotocols (212 files). Nothing there was edited, moved or run. Every quote below was
copied from a Read of that file in this session, with its line number(s). Claims about the Maestro come from
C:\Users\the user\.claude\skills\skill-maestro\SKILL.md (read this session); I did not read maestro.py, so "Maestro
already has X" means "SKILL.md says it does".

## 0. Which version is newest (by version tag, date and size; duplicates "(1)", "(2)" are byte-identical copies)

| family | newest file | date | note |
|---|---|---|---|
| Full order corpus (orders 0-100) | `Protocolsforrunning - Copy\AI_OPERATING_PROTOCOLS_26.txt` | 2026-08-22 | v1.0 frozen body + zeta snapshot; `_3(#)` at root is an early fragment |
| Orders 101-110 (economy, audit debt, autonomy) | `Claudeprojects\PROTOCOL_SOURCE_104-107`, `_108-109`, `_110`, `_response_budget` (103) | 2026-08-23 | never merged into a regenerated feed |
| Measured successor of the corpus | `Protocols2\KERNEL_PROTOCOL_v0_1.txt` (= Protocols1 `KERNEL_PROTOCOL_v0.1.txt`) | 2026-08-27..31 | built by selection from a blind-judged pilot |
| Minimal seed | `Protocols2\SPARK_PROTOCOL_v0_1.txt` | 2026-08-27 | 5 rules, ~1.8 KB |
| How the kit composes | `Protocols2\LOADOUT_CARD_v0_1.txt` (2754 B; the 2535 B Protocols1 copy is older) | 2026-08-29 | |
| Drift wrapper | `Protocols2\GOAL_DRIFT_DETECTOR.md` | 2026-08-29 | |
| Calibration | `Claudeprojects\CALIBRATION_KIT_COMPLETE.md` (supersedes `BLIND_CALIBRATION_KIT_v2.md`, which superseded v1) | 2026-08-27 | |
| Settings / dial panel | `CROSS_POLLINATION_SETTINGS (3).md` (34.5 KB, 246 dials) | 2026-08-21 | |
| Hybrid for Claude Code | `ProtocolsforclaudeWORK\THE_LIVING_PROTOCOL_v1.md` | 2026-10-06 | newest general protocol |
| Restriction engine | `ProtocolsforclaudeWORK\CAGEWRIGHT_AI_v0.1.txt` | 2026-10-10 | parent of the code-cage skill |
| Newest of all | `Moneymakers\MARKET_FIRE_v0_1.md` | 2026-10-11 | synthesis; self-labelled "HYPOTHESIS, UNMEASURED" |
| Generative stack | `MULTI_PROTOCOL_STACK_v2_HARDENED.md`, `MODULAR_HARNESS_01..04` | 2026-08-23 | Fascination Drive and its taxes |

The one measured fact in the corpus that bears on all of this: `Protocolsforrunning - Copy\protocol_eval_pilot_2026-08-27.md`
L51-52 "The small artifacts won. P1 (base, 6KB) and P6 (codex, 3KB) tied for the best same-model gain (+14 over
control)", and L75-77 "The protocol tax is real and measurable. Judges' usefulness scores were inversely related
to protocol size". That was a single-run pilot (L81-82: "ranks within ~3 points should be read as ties"). It argues
for adopting few mechanisms, in small form.

---

## 1. The mechanisms (20)

Format: **name**: quote (file:line) / what it means / how the Maestro could embody it / already present?

### A. Choosing between options (anti-laziness, burning the cheap reading)

**1. HARVEST THE RIVER, then BURN it (CAGEWRIGHT)**
> "HARVEST. In ONE line, write the answer you would give with no cage, and show it. This is the river." (`CAGEWRIGHT_AI_v0.1.txt` L56-57)
> "Your pull is toward the typical answer, and being told to "be creative" doesn't move that pull. Deleting the destination does." (L18-20)

Meaning: before choosing, write down the lazy default in plain sight; anything you then pick must beat it on purpose.
Maestro: print a `RIVER:` line, which is the pick the bare skill-finder (or the agent's first instinct) would make. The chosen set must
either keep the river with a stated fit reason or name why it lost. Optional `--burn` mode for "most fascinating" asks: list the 3 obvious skills
and forbid them and their family for that run.
Already: partly. EASIER_NOT_CALLED_FOR catches the coasting pick after ranking, but the river itself is never shown.

**2. The cage ceiling: at most three live restrictions / three law files**
> "CEILING: never more than three live restrictions ... Past three, the work turns into ritual instead of invention." (`CAGEWRIGHT_AI_v0.1.txt` L50-51)
> "Never feed more than three law files. The pilot's size law: gains flatten by ~6KB, cost doubles by ~50KB" (`LOADOUT_CARD_v0_1.txt` L18-19)

Meaning: past about three active instruments, overhead rises and quality does not.
Maestro: a hard cap of 3 skills per agenda phase, and of about 5 for the whole run, unless the user gives a scope word. A 4th skill has to replace one.
The reading budget then follows from the cap.
Already: DIVERSITY limits a family to two, but there is no cap on the total.

**3. Emphasis does not scale effort; scope words do**
> "Emphatic language in the request does not change the correct length or effort of the answer; explicit scope words do." (`AI_OPERATING_PROTOCOLS_26.txt` L237-238)
> "my superlatives do not scale your output." (`COUNTERWEIGHT_PROTOCOL_PORTABLE.md` L27)

Meaning: "use your FULL array of skills" means the same as "use skills". "Three skills" or "exhaustive" is the kind of wording that changes the size.
Maestro: the asking words are already stripped for PLAIN READING ADDS. Extend this so they also cannot raise the number of chosen skills. Only scope words
("all", "N", "exhaustive", "brief") set the cap in #2.
Already: half. The asking-word stripping exists, but only for retrieval.

**4. Cheapest decisive check / highest-leverage discriminatory action**
> "If a cheap independent check exists and you skipped it, the claim is not made yet." (`AI_OPERATING_PROTOCOLS_26.txt` L177-178)
> "Select the single concrete next step that most strongly shifts the relative standing of the two interpretations. State, before acting, the strongest reason that step could fail to decide the question." (`THREE_INSTRUMENT_CRITICAL_PROTOCOL.md` L29-30)
> "rank candidate directions by decider-cost ascending" (`Claudeprojects\DISCOVERY_STEERING_RULES.md` L44)

Meaning: when two options are close, do not argue. Find the cheapest action that would separate them, and do that action first.
Maestro: for every near-tie the sheet prints a `TIE-DECIDER:` line naming the cheapest separating read (the shorter SKILL.md's "Use when" section, or the
section that names the needed output) and the reason the read might not decide. The agent reads that section before picking.
Already: no. Near-ties currently fall through to fascination and favour.

**5. Aesthetics may SELECT, never EVALUATE**
> "Aesthetics may guide problem SELECTION (what to pursue); it is banned from claim EVALUATION (what is true)" (`AI_OPERATING_PROTOCOLS_26.txt` L470-472)

Meaning: fascination and favour may steer which skills are worth trying. They may never count as evidence that a skill fit or worked.
Maestro: this is the formal statement of the fit-first rule. One more consequence: a `fascinating` or `favourite` rating must not feed the opening book as
evidence of fit. Only `useful` (and `wrong`) should move fit priors.
Already: mostly. Fit comes first and bonuses are capped. Whether the opening book counts `fascinating` as a hit is unchecked, because I did not read maestro.py.

### B. Grading claims and gates before prose

**6. Grade every claim, six-grade scale, weakest input wins**
> "OPEN known-unsolved (no deciding computation exists — distinct from S2); NULL honestly-failed (filed at equal prominence). Two data points never make a law. Derived claims inherit the weakest input grade." (`Protocols2\KERNEL_PROTOCOL_v0_1.txt` L63-66)

Meaning: each "why this skill" is a claim and should say how strong it is.
Maestro: a grade field on each chosen line. S1 = rated `useful` on a similar past task (opening book, n shown). S2 = fit judged from the full SKILL.md text
after a read receipt (decider: run its FIRST MOVE). S3 = name, description or network match only, unread. The agenda's grade is the weakest of its staffed
phases. A sheet whose only grade is S3 is labelled as such.
Already: no grades. Read receipts are the raw material for them.

**7. Gates before prose / self-report is not evidence**
> "Never write a sentence stating a numerical result, a PASS/FAIL verdict, or a success claim in the same step that runs its verification." (`AI_OPERATING_PROTOCOLS_26.txt` L159-161)
> "SELF-REPORT IS NOT EVIDENCE. "I followed rule X" proves nothing; only a record written by code that ran the check does." (`THE_LIVING_PROTOCOL_v1.md` L65-66)

Meaning: "I used skill X" counts only if a record written by the tool exists.
Maestro: `rate <run> <skill> useful` is refused unless that run holds a `read` receipt for the skill. The final report may say "used" only for skills with
both a read receipt and a rating.
Already: read receipts, yes. Tying the rating to the receipt is new.

**8. The Final Sweep (a separate pass, after the work)**
> "Before delivery, one SEPARATE read of the draft hunting only for: (a) any number absent from script output or citation ..." (`KERNEL_PROTOCOL_v0_1.txt` L132-138)
> "The failure mode of this protocol system is OPTIMISM, not DISHONESTY. ... in-moment catch rate measured at 0%, later-gate catch rate at 100%" (`Claudeprojects\TRUST_SURFACE_CALIBRATION.md` L24, L28)

Meaning: overclaims are not caught while writing. They are caught by a later, separate check. That measurement was N=1 and self-audited (S2), but the
signature it found is consistent.
Maestro: a `maestro.py close <run>` step. It lists the chosen skills with read and rating state and flags three things: chosen but never read, read but
never rated, and claimed in the report but absent from the run. That is the post-generation gate.
Already: no. Receipts exist, but nothing reconciles them at the end.

**9. Organizing is not verifying (the quarantine firewall)**
> "Operations on quarantined material -- sorting, cross-referencing, counting, "convergence" tallies -- are META-DATA about unverified claims and inherit the claims' UNVERIFIED grade." (`PROTOCOL_SOURCE_108-109_edit_here.txt` L35-37)
> "Convergence among unverified claims multiplies confidence without adding truth." (L40-41)

Meaning: three retrieval readings agreeing on a skill is not evidence that it fits. Fusion is still organization.
Maestro: label fused ranks `ORGANIZED` and fit judged after a read `VERIFIED` (this connects to #6). The "network lifted it" bonus should never be quoted to
the user as the reason a skill fits.
Already: SKILL.md says "The printed ranking is evidence, not the verdict". That is close, but the sheet carries no label.

### C. Antibodies and calibration

**10. The antibody rule, with recurrence escalation and a coverage metric**
> "Every erratum/incident MUST name its antibody: the mechanical guard ... RECURRENCE ESCALATION: a failure class recurring after its antibody exists is a structural incident" (`AI_OPERATING_PROTOCOLS_26.txt` L884-889)

Meaning: an antibody targets a failure class, not one instance. A recurrence means the antibody itself is too weak.
Maestro: if a skill is rated `wrong` again on a task similar to an earlier `wrong`, escalate. Widen the hold-out from that skill to its family or its
trigger phrase, and print `ANTIBODY RECURRENCE`. Report antibody coverage: the share of `wrong` ratings whose skill is now held out on a re-probe.
Already: the basic antibody exists (wrong on a similar task leads to hold-out). Escalation and coverage are new.

**11. Kill-test every guard**
> "KILL-TEST EVERY GUARD. A new safeguard is not trusted until it has refused something once, on a planted violation. A guard that has never died has never lived." (`THE_LIVING_PROTOCOL_v1.md` L189-190)

Maestro: `--selftest` should plant violations against each of its guards. Plant a `wrong` rating and check that the skill is held out. Plant an easy
lookalike and check that EASIER_NOT_CALLED_FOR fires. Feed a task with no checker and check that ROLE_ADDED: verify fires. Feed an unread skill and check
that `rate useful` is refused (#7).
Already: there are 12 selftest checks. Whether each guard has a planted-violation test is unknown, because I did not read maestro.py.

**12. Reopening a sealed path needs a new object**
> "State the exact new controlled object that is claimed to satisfy the reopening condition." / "Sentiment, the passage of cycles, or the mere desire for a positive result do not constitute new controlled objects." (`ProtocolsforclaudeWORK\DO_NOT_REOPEN_LIST.md` L69, L73)

Meaning: a held-out option comes back only when something concrete has changed.
Maestro: an antibody lifts automatically when the skill's SKILL.md hash changes (registry.json already stores the hash). Otherwise it stays, and the sheet
says `HELD OUT (wrong on <run>); reopens on SKILL.md change`.
Already: hashes exist. This expiry rule is new and cheap.

**13. Blind calibration by graders the subject cannot bias**
> "The subject's own ~42% self-score is one point UNDER SUSPICION, never the reference." (`Claudeprojects\CALIBRATION_KIT_COMPLETE.md` L28-29)
> "The measurement is the SPREAD + OVERLAP, not any single number." (L27-28)

Meaning: ratings an agent gives its own picks run lenient. Independent graders are the reference, and the spread between them is the result.
Maestro: record who gave each rating (`by: self|max|grader`). Weight `max` above `self` in the opening book. Every so often (for example every 20 runs) hand a
blind grader (a fresh subagent, ideally a different model family) the task plus the work, without the Maestro's sheet, and ask which skills were useful or
wrong. Then report self-vs-grader agreement.
Already: no. Every rating is currently treated the same.

### D. Excitement tax, fascination control, effort placement, motivation

**14. The excitement tax**
> "The more starred, celebrated, or narrative-satisfying a claim, the MORE verification it gets, not less: every top-tier flagged claim receives one additional independent gate before filing. (Audit of this record: the claims that later died were disproportionately the most celebrated ones.)" (`AI_OPERATING_PROTOCOLS_26.txt` L530-533)

Maestro: a skill whose main reason is fascination, favour or NEW status pays one extra gate before it enters the agenda. Its SKILL.md must be read and
its FIRST MOVE must name a runnable command or output. Otherwise it goes to a "worth a look" line, not the agenda.
Already: no. Fascination is currently only a tiebreak bonus.

**15. Bounded fascination (levels with hard stops), and intensity measured by constraints broken**
> "“Endless” or unbounded fascination-seeking is forbidden." / "Volume of alternative fascinations does not count as intensity." (`MODULAR_HARNESS_04_BOUNDED_FASCINATION_INTENSIFICATION.md` L30, L32)
> "A chase may escalate only when the last cycle produced a new concrete object or a sharp negative." (`Moneymakers\MARKET_FIRE_v0_1.md` L73-74)
> "Intensity is measured by the constraints a rival is willing to break, not by verbosity" (`MULTI_PROTOCOL_STACK_v2_HARDENED.md` L96)

Meaning: this is the motivation-engine half with brakes. Follow the strongest pull at full intensity, but each escalation must be paid for with a concrete new
result, and listing more fascinating options is not intensity.
Maestro: a `fascination` dial with three levels. L1 (default): one fascinating pick at most, as a tiebreak. L2: one pick allowed on fascination, and it must
name the constraint it breaks relative to the river (#1). L3: a whole phase is staffed for fascination, for one cycle only, and it drops back to L1 unless
that cycle produced a concrete artifact. The level is printed on the sheet.
Already: no dial, only the tiebreak bonus.

**16. Goal-drift detector (object/meta ratio) and the ratio floor**
> "TRIGGER: N consecutive META turns (default N=3), OR the object:meta ratio falls below 1:4" (`Protocols2\GOAL_DRIFT_DETECTOR.md` L51)
> "Meta-work can run forever without ever being wrong; object-work gets graded by the world. Prefer the thing that can be wrong." (L67-68)
> "This detector is itself META. It must not become the drift it detects." (L82-83)

Meaning: the Maestro is meta-work by nature, so it needs a governor against eating the task.
Maestro: the ledger already knows whether a run was followed by `read`, `rate` or a FIRST MOVE. Tag a run OBJECT if its FIRST MOVE (or any rated skill) led
to an artifact, and META otherwise. If the last 3 runs in a project were META, `score` opens with one line: "3 runs without work; do the FIRST MOVE or say why".
Already: FIRST MOVE pushes toward object work. The ratio and the alarm are new.

**17. Autonomy raises the rigor floor; open debts are surfaced**
> "an open-ended or autonomy-granting prompt ("proceed", "execute anything you want", ...) does NOT lower the rigor floor -- it RAISES it." (`PROTOCOL_SOURCE_110_edit_here.txt` L18-20)
> "Naming a decider and not running it is NOT compliance with order 75 -- it is a deferred obligation." (`PROTOCOL_SOURCE_108-109_edit_here.txt` L20-21)

Meaning: when the user says "use your full array" or "do what interests you", the agent drifts toward production. The protocol's answer is more verification,
plus a ledger of checks that were promised and never run.
Maestro: when the task matches open-ended or asking-word patterns, VERIFY becomes mandatory. ROLE_ADDED: verify fires even when a chosen skill could fail a
check, and the verify skill must have a read receipt. Every run that was not rated is an AUDIT DEBT, and `score` prints the count and the oldest debt.
Already: ROLE_ADDED: verify, partly. The debt surfacing is new.

**18. The response-budget compact (an opening quote, not a closing receipt)**
> "DECLARE THE BILL FIRST (top-of-turn manifest). Before substantive work ... the STAGES it contains, which stage THIS turn executes, and an honest READ on whether the whole ask fits" (`Claudeprojects\PROTOCOL_SOURCE_response_budget_edit_here.txt` L19-22)
> "NAME THE FIRST THING CUT (planned degradation)" (L34) / "THE COMPACT IS CHEAP OR IT IS OFF." (L48)

Maestro: the reading budget gets one more line, `IF SHORT: cut <the fascination pick / the LAND phase extras> first; never the VERIFY skill`. It is skipped
when the task obviously fits.
Already: the reading budget (char counts) and phases exist. The planned first cut is new.

### E. Context and memory across sessions, ledgers, dials

**19. Branch lockdown: passed-over options keep a re-entry door**
> "for every option not taken — the exact re-entry state (what is banked, what the first step of resumption is)." (`AI_OPERATING_PROTOCOLS_26.txt` L376-377)
> "Branches are never deleted: they are closed with an outcome ... or remain open doors." (L379-380)

Maestro: the "strongest skill passed over" line becomes `UNTAKEN: <skill> | re-enter if <condition>`. Example: "if the VERIFY phase finds the null rate
untestable, use sprt-sequential". It is logged to the ledger so a later run on a similar task can see the door.
Already: half. The strongest passed-over skill is named, but it has no re-entry condition and is not logged.

**20. Locked integrity spine, settings echo, and learning that proposes but never silently applies**
> "no preset may disable C-core ... the integrity spine is not adjustable downward." (`CROSS_POLLINATION_SETTINGS (3).md` L201-202)
> "the mission header echoes the resolved configuration" (L217-218)
> "P05 | dial_suggestion | on|off | on | AI may propose (never silently apply) new settings" (L285)
> "an illegal configuration should be unrepresentable, not merely discouraged." (`AI_OPERATING_PROTOCOLS_26.txt` L105-106)

Meaning: dials are welcome, except that the honesty core cannot be turned off, and every run states the settings it actually used.
Maestro: when dials arrive (fascination level, cap, burn), print one resolved-settings line on the sheet. Never add flags that disable receipts, the verify
role or antibodies. Those options should simply not exist. Ratings may nudge defaults only at a conservative rate.
Already: half. Bonuses are capped, and there is no flag to switch off the verify role (per SKILL.md). There is no settings echo yet.

### Also relevant but not in the 20 (one line each)

- **Every rule pays rent** (`THE_LIVING_PROTOCOL_v1.md` L138-140; `PROTOCOL_RENT_LEDGER.md` L36 lists 25 "DORMANT-NO-RECEIPT" orders). Count how often each
  Maestro guard actually fired (from the ledger) and prune dormant ones by fire history, never by taste.
- **Count every variant tried** ("a result picked from N attempts is judged against N", `MARKET_FIRE_v0_1.md` L84-85). The Maestro already
  discloses "72 weight sets tried" and keeps a frozen TEST half. Keep doing that.
- **Crystallization / external-selection risk** (`PACKET_SYSTEM_UPDATES_AND_LIVE_RISKS 3.md` L39, L41-42). An opening book can freeze a local minimum
  (picked because it was picked). Keep one non-book slot open per run.
- **Invisibility law / G7 VANISH** (`KERNEL_PROTOCOL_v0_1.txt` L51-53, L105-112). The reader should see the effects, not the apparatus. "What to show the user"
  already keeps the sheet short; keep grades as compact tags.
- **Count verification** ("printing without comparison is theater", `AI_OPERATING_PROTOCOLS_26.txt` L690-692). `new` and `registry` should compare the
  skill count against the expected 669 and halt on a mismatch.
- **Stop rule** ("Three failed attempts at the same closure = stop", `AI_OPERATING_PROTOCOLS_26.txt` L225). After three rejected picks for one phase,
  mark the phase EMPTY and offer skill-foundry. This is already close to "When nothing fits".

## 2. What the Maestro already has under another name

| Maestro (SKILL.md) | SLOPprotocols name | gap |
|---|---|---|
| ANTIBODY (wrong on similar task -> held out) | Antibody rule, order 91 | no recurrence escalation, no coverage metric, no reopen-on-new-object (#10, #12) |
| Read receipts | Receipt-on-success, order 106; Self-report is not evidence, LIVING 2.10 | ratings not bound to receipts (#7) |
| Fit-first / EASIER_NOT_CALLED_FOR | CAGEWRIGHT KILL + harvest; aesthetics-select-not-evaluate, 41d | the river is not shown (#1) |
| ROLE_ADDED: verify | G4 SELF-ATTACK; known-good and known-bad, LIVING 2.5 | not raised on open-ended asks (#17) |
| Opening book and ratings | P01 dial_learning / J06 preference_memory; P04 mission_postmortem | no rater identity, no blind calibration (#13) |
| Phased agenda UNDERSTAND->BUILD->VERIFY->LAND | Workflow summary (orders 1-12); Oscillatory α->β->γ | none needed |
| Context block from the phase map | State packet, order 33; boot checklist, order 86 | does not surface standing debts (#17) |
| Reading budget | Finite-generation budgeting, order 34; Response budget compact, 103 | no planned first cut (#18) |
| STAY INSIDE | Scope freeze, order 23; Ask echo, order 50; Readback, LIVING 4.5 | no literal-reading fork line |
| FIRST MOVE | Continuation token, order 35; MARKET FIRE "START ... the first gate you will run" | none needed |
| `eval` with frozen TEST half, revert-if-worse | KERNEL Layer 3 amendment rule; Anti-Goodhart, order 99 | the battery must grow (KERNEL L160-161) |
| PLAIN READING ADDS (asking words stripped) | Emphasis does not scale effort, order 11 | the stripping should also cap the skill count (#3) |
| DIVERSITY (third from one family yields) | Titanic-mismatch / anti-crowding steers (D1, D8) | none needed |
| NEW skills since the last look | Sibling-diff, order 72; registry | no count check against an expected total |

## 3. The five I would adopt first (cheapest, highest leverage, each checkable)

1. **#7 + #8, receipt-bound ratings and a `close` sweep.** This turns "I used the skills" from self-report into a record. It is cheap (the ledger already
   holds reads), and it targets the measured failure mode: optimism caught only by a later gate.
2. **#1, show the RIVER.** One line, and it makes anti-laziness visible and auditable. the user sees the default pick and the reason it was kept or beaten.
3. **#6 + #9, grades on each pick (S1 record / S2 read / S3 unread), with fused ranks labelled ORGANIZED.** This makes the sheet honest about how strong
   each "why" is. The data needed (receipts, opening book) already exists.
4. **#14 + #15, excitement tax plus a three-level fascination dial with hard stops.** This is the motivation engine with brakes. Fascination may pick a
   skill only after one extra gate, and escalation needs a concrete artifact.
5. **#10 + #12, antibody escalation and reopen-on-hash-change.** Both are mechanical, testable in `--selftest` with planted violations (#11), and use the
   hash the registry already stores.

All five are proposals (S3 until measured). By the corpus's own amendment rule (`KERNEL_PROTOCOL_v0_1.txt` L156-158) and the Maestro's own revert rule,
each should be run through `maestro.py eval` and the with/without test tasks, and dropped if the held-out numbers fall.
