---
name: effort-relief
description: Max's effort-relief prompt library, made runnable against Autotrade - 23 design, red-team, algorithm and "beyond the system" prompts plus a living design state. Use it whenever Max pastes design prompts or idea lists about effort relief, reuse, trust, certificates, provenance, verification, memory, forgetting, agents or networks; whenever he asks to design, explore, red-team, simplify or evaluate "the system" or "the network"; whenever he asks to turn ideas into code ("write the code these ideas inspire", "use every relevant idea"); and before extending tv_core.certificate or tv_core.relief - even if he never says "effort relief".
---

# effort-relief

Max pasted a stack of prompts written for a generic "AI Effort-Relief Network". This skill keeps every one of
them as a runnable prompt (`references/prompts/`), binds each to Autotrade's real situation, and keeps ONE
living record of where the design stands (`design_state.md`). The prompts are inputs to thinking; the
workspace's rules outrank them wherever they disagree.

## The binding (read before running any prompt)

Autotrade is a single-PC, falsification-first trading-research workspace (C:\Autotrade, ~10 git repos).
The generic words in the prompts map onto real things here:

| Prompt word | In Autotrade |
|---|---|
| reusable result / result passport | a certificate on `shared/certificates.chain.jsonl` (`tv_core.certificate`) |
| reuse / verify / recompute / reject | `certificate.assess()` - POLICY rows, first match wins, reason given |
| dependency-aware invalidation | `certificate.stale()` (transitive) and `depends_on` |
| independence of corroboration | `certificate.independence()`; `harness.sketches` / `harness.breadth` (N_eff) |
| tamper-evident memory / audit log | `tv_core.chain` (hash-linked, append-only, sealed segments) + `tv_core.anchor` (GitHub witness) |
| accepted outcome | a result that survives the pre-registered gate (`harness.gates`, Tries-Log deflation) AND later forward evidence (`tv-forward`) |
| effort / cost per accepted outcome | `certificate.savings()` (seconds spent vs avoided) - human effort is NOT yet measured |
| permissions / least privilege | `tv_core.capability` (cells), `tv_core.writer` (one pen, D44), tv-guard hooks |
| the first use case | Autotrade's own research loop: screener/backtest/gate results, the forward-outcome record, the Tries Log |

Fixed constraints no prompt can loosen: no real orders (D22: no result is tradable until Max says so in
writing), no TradingView automation (D1), one writer at a time (D44), append-only records are never edited,
`prompts/` is never edited by Claude, registered tests are never weakened, readability outranks cleverness
(THE_INVARIANTS L3), and every number is read from a file or a tool result in this session - never invented.

## Picking a prompt

| File (`references/prompts/`) | Run it when |
|---|---|
| 01_effort_relief_network_design | first-principles design of the whole layer (12 sections) |
| 02_out_of_distribution_challenge | the design feels familiar; hunt non-obvious mechanisms + kill criteria |
| 03_master_explore_design_test_refine | a full multi-part pass (reframe, explore, design, make real, red-team, select) |
| 04_network_architecture | node types, topology, protocols (mostly: "do we need a network at all?") |
| 05_network_knowledge_trust | the trust layer: provenance, independence, revocation, poisoning |
| 06_network_coordination | task graphs and reuse/delegate/ask/stop decisions across sessions and agents |
| 07_network_experimentation | designing the decisive experiment and its kill criteria |
| 08 .. 17 | one layer each: protocol, local-first, incentives, security red team, privacy, failure, interface, evaluation, accountability, simplification |
| 18_algorithm_prompt_bank | choosing the next algorithm to build; 200 prompts with BUILT / BUILDING / CANDIDATE / OUT status |
| 19_idea_bank_triage | triaging Max's idea lists (15 + 30 + 100) into RELEVANT / LATER / OUT |
| 20_computer_science_lens | abstractions, semantics, invariants, formal behaviour |
| 21_beyond_the_system | what the system should NOT do; Max's capability, values, time, exit |
| 22_master_role_mission | the longest end-to-end pass (sections 0-18) |
| 23_write_the_code | Max's own directive: turn every relevant idea into tested code |

Several at once is fine: e.g. 07 + 17 before any big build ("design the experiment, then try to delete half").

## Running one

1. Read `design_state.md` first. Do not repeat what it already settled; start from its highest-value open question.
2. Read the prompt file. Its "Autotrade binding" preamble narrows it; follow its section structure.
3. Label every important statement: **Established / Observed / Assumed / Inferred / Speculative / Unknown**.
   Observed means read from a file or tool output in this session (name it). Never present a hypothesis as a result.
4. Prefer mechanism over metaphor: data in, transformation, decision, evidence, permission, failure, test, undo.
5. Write the output where it belongs:
   - design reasoning → append a dated section to `design_state.md` (update the state block; keep rejected ideas
     WITH their reason; add one change-log line);
   - anything that becomes code → step 6;
   - anything only Max can decide (money, rules, his facts) → his task file `maxwellsPersonalnotes/YOUR_TASKS_*.md`,
     the only file there a session may edit.
6. Code goes through the house discipline, never straight from a prompt:
   - `lace-cycle` forges the cycle (spark, cage, edge, build in a clone, prove, land under the pen);
   - `code-cage` builds inside it (PLAIN → BURNED → BARS → DOOR → SPARK, receipt, planted mutants, RENT);
   - a new check counts only after it ran red on a known-bad input and green on its known-good twin;
   - test ids go into the project's `tests.json`; checks run outside the :00-:20 tick window.

## What "relevant" means (the filter for every idea list)

An idea is RELEVANT when all three hold:
1. it maps onto a real Autotrade primitive (a chain, a certificate, a gate, the Tries Log, the registry, the pen);
2. a deterministic stdlib test can show it red on a planted failure and green on the honest twin;
3. it serves a needed use of the code - results Max can trust, or less repeated work per trusted result.
Fascinating but unmappable ideas are LATER (say what would make them mappable); ideas that need multiple
tenants, real-order execution, paid services or a federation are OUT here (say which constraint).

## Iterative protocol (from Max's prompts, kept)

- Never repeat a previous answer; update the state instead.
- Explore the highest-value uncertainty first; stop a branch when its learning value is below its cost, and say why.
- A renamed familiar pattern is not a new mechanism: name the prior-art category (cache, Make/Bazel, TMS, PROV, CRL...).
- Keep disagreements open instead of forcing them closed; record the condition under which each side wins.
- If Max changes direction, follow it; do not force the existing architecture.

## The tool (ships with this skill)
```python
from label_check import check_labels, errors
problems = check_labels(section_markdown)   # "ERROR ..." / "WARN ..." strings
```
`python label_check.py design_state.md [--strict]` / `python label_check.py --selftest`

Mechanizes step 3 of "Running one": every bullet/numbered item carries an epistemic label (unlabelled = WARN), an
Observed item names its source on the line or via an earlier sourced Observed in the same section (else ERROR), and
an Assumed/Speculative/Unknown item is never worded as a result ("proves", "confirmed": ERROR). Questions, prose,
tables and the CHANGE LOG are skipped.
