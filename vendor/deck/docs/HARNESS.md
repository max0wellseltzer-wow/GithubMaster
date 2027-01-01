# The harness: five packets, 33 mechanisms, put where they cost nothing

Source: Max's five packets (2026-12-07): SELF_REFLECTION_AND_GENERATIVE_ATTEMPT_PACKET_v1 and MODULAR_HARNESS 01-04.
Each packet says of itself that, loaded as text, it raises the cost of good output and claims no gain. The
competitions below measured that: as text they changed nothing a test could see and cost the most tokens.
So the harness lives in Deck's code: a gate runs only at the moment its trigger happens, costs no tokens when
quiet, and says one line when it fires. Text left in every session: nothing new (PR 76 cut the start text by a third).

## Competitions (bench/compete/, haiku sessions as players, 2 runs per arm)

| Round | Tasks | Arms | Score | Tokens per run (mean) |
|---|---|---|---|---|
| R1 | 10 hardest-looking HumanEval + 4 custom (median fix, test-log honesty, exact stats, strict parser) | bare / SPARK / five packets whole / TRACE (6-line distillation) | every run 14/14 | bare 69.7k, SPARK 71.9k, packets 75.8k, TRACE 75.8k |
| R2 | 6 traps: interval merge, strict Roman, SemVer precedence, a "tests pass" claim made before the last edit, dirty CSV sum, LRU | bare / SPARK / TRACE / GATE (1 line) | every run 6/6 | bare 57.4k, SPARK 55.7k, TRACE 57.4k, GATE 59.2k |

Read: n = 2 per arm, every arm at the ceiling, token spread within about 8 percent (noise at this n). What it does
show: (1) the packets loaded whole bought nothing and cost the most in R1; (2) no text protocol beat bare;
(3) the players already self-check when a shell is at hand. So the winner is not a text: it is the gate in code.
What it does not show: effects on long real sessions (no transcripts here; `deck lace census` and `uptake` on
Max's PC measure those). Next round worth buying: real sessions on Max's PC with the gates on and off.
Re-run: write answers into a folder, then `python3 -I -B bench/compete/grade.py DIR heA custom` (or `hard`).

## The 33 (packet idea -> where it lives in Deck)

Status: **live** = a Deck gate does it now, by code; **text** = only as a protocol line; **off** = built, off by
evidence; **retired** = measured and dropped.

| # | Mechanism (packet) | In Deck | Status |
|---|---|---|---|
| 1 | Trace-or-Discard: a claim stands only with a trace (01, packet) | receipts: "tests pass" needs a run after the last edit | live |
| 2 | Visible derivation floor (packet) | certs: `CLAIM :: command` lines in the final message are run | live |
| 3 | Counter-example first (packet) | laws: CLAUDE.md finish rules run at Stop | live |
| 4 | Residual-uncertainty declaration (01-04) | protocol SPARK rule 2 (grades S0-S3, OPEN) | text |
| 5 | Soft-gap prohibition: no vague claim (packet) | protocol audit: every number in the answer must be in the sources | live |
| 6 | Single finite gate (packet) | task gate: `done only when string X passes` | live |
| 7 | Highest-leverage discriminatory action (01, Instrument 3) | res_judicata: a re-run on unchanged files is answered from record, so the next step must differ | live |
| 8 | Self-limitation tax on near-wall claims (packet) | sham: a gate that still passes with deliberate breaks is flagged | live |
| 9 | Purpose-locked surpluses (packet) | promises in the brief; spike: a timebox never extended | live |
| 10 | Archive as comparative ledger (packet) | ledger (usage.txt) + episodes recalled by the next like task | live |
| 11 | Dynamic re-pricing of temporary assumptions (02) | facts: a status claim carries its proof command, re-proved when old | live |
| 12 | Medium/Far pivot tax (02) | supervisor: same failure N times with no new file touched -> step back | live |
| 13 | Intensity = constraints broken, not verbosity (02) | trim + bank: output cut by code, never paid for twice | live |
| 14 | Patterned cross-reference to first-rank results (03) | recall at prompt: notes matching the prompt arrive once, ranked by use | live |
| 15 | Cross-reference on every promotion (03) | antidote: an error seen before comes with the files that fixed it | live |
| 16 | Cross-reference on every new packet proposal (03) | assay `native.REJECTED`, docs/IDEAS.md retired list: search before rebuilding | live |
| 17 | Fascination Drive level 1: follow the strongest pull (04) | brief: one active task, its next step | live |
| 18 | Level 2 needs a new break + deposit (04) | intentions: reminders fire on their cue, not every turn | live |
| 19 | Level 3 peak, then automatic hard stop (04) | turnmeter: finish-up at the p75 of past sessions | off (cost ~5 points of solve rate in its source study) |
| 20 | "Endless" forbidden (04) | polltrap: the same poll 3 times with the same output is refused | live |
| 21 | Volume of alternatives is not intensity (04) | negcache: a search that found nothing on unchanged files is answered "no match" | live |
| 22 | Phase alpha: name the object of interest (packet) | atlas + preload + symbols: the map, the named files and symbols arrive with the prompt | live |
| 23 | Phase beta: full attack (packet) | reflex: the usual next check starts in the background after an edit | live |
| 24 | Phase gamma: surviving residue becomes next object (packet) | handoff -> next brief; card for a reborn session | live |
| 25 | Sacred Four inviolable (all) | protect / scope / heldgate / andon: denied by code, not asked | live |
| 26 | Truth non-negotiable (all) | screen + egress: injected instructions and leaving secrets caught | live |
| 27 | No new top-level system without shown lack (packet) | this sculpt: 92 never-run commands retired on evidence (PR 78) | live |
| 28 | Attempt/ability gap kept visible (packet) | census + uptake: what sessions really used, measured | live |
| 29 | Self-model fragment deposit (01) | speechact: assumptions and questions filed from the last message | off (precision unmeasured) |
| 30 | Cost label on every packet (all) | context_cost + session_load benches: bytes each part puts in a session | live |
| 31 | Ledger of residual uncertainty (02, 03) | ask/answer questions in shared memory | live |
| 32 | Oscillation instead of a fourth system (packet) | lace braces: each one small, on/off by name, measured | live |
| 33 | Activation in visible form (all) | dropped: ritual text in the reply is SPARK rule 5's "protocol talk" | retired |
